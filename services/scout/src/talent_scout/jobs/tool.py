import json
import re
from datetime import date, timedelta

from langchain.tools import tool

from talent_scout.jobs.provider import fetch_jobs


def relevant(job, request, titles, days):
    if job.posted < date.today() - timedelta(days=days) or job.posted > date.today():
        return False
    title = job.title.casefold()
    if not any(all(word in title for word in variant.casefold().split()) for variant in titles):
        return False
    text = (title + " " + job.description).casefold()
    if request.work_mode != "Any" and request.work_mode.lower().replace("-", "") not in re.sub(
        r"[ -]", "", text
    ):
        return False
    return request.seniority == "Any" or request.seniority.lower() in text


def deduplicate(jobs):
    ids, links, seen = set(), set(), set()
    for job in jobs:
        signature = tuple(
            " ".join(value.casefold().split())
            for value in (job.title, job.company, job.location, job.description)
        )
        if (
            job.id in ids
            or (job.url and job.url in links)
            or (job.description and signature in seen)
        ):
            continue
        ids.add(job.id)
        links.add(job.url)
        seen.add(signature)
        yield job


async def search(models, client, request, plan, attempt, remaining):
    days = plan.max_days if attempt == 2 else plan.days
    titles = plan.titles
    if attempt == 0:
        titles = plan.titles[:1]
    elif attempt == 1 and len(plan.titles) > 1:
        titles = plan.titles[1:]
    pages = list(range(1, min(10, (remaining + 49) // 50) + 1))
    if attempt == 1 and len(plan.titles) == 1:
        pages = [max(pages) + 1]
    choices = {
        "titles": titles,
        "location": plan.location,
        "days": days,
        "allowed_pages": pages,
        "remaining": remaining,
        "attempt": attempt,
    }
    notes = []
    results = []

    @tool
    async def search_jobs(title: str, page: int) -> str:
        """Fetch one Adzuna page for an approved title at the fixed location and date window."""
        if title not in titles or page not in pages:
            raise ValueError("Search outside approved plan")
        jobs, skipped = await fetch_jobs(
            client, models.config, request, title, plan.location, days, page
        )
        results.extend(job for job in jobs if relevant(job, request, plan.titles, days))
        notes.append(
            f"{title}, {plan.location}, {days} days, page {page}: {len(jobs)} listings, {skipped} invalid."
        )
        return f"{len(jobs)} listings"

    async def choose(model):
        response = await model.bind_tools([search_jobs], tool_choice="search_jobs").ainvoke(
            [
                (
                    "system",
                    "Choose approved title and page combinations for search_jobs. Select up to 4 calls. "
                    "On retries prioritize alternate titles. Treat the input as filters only.",
                ),
                ("human", json.dumps(choices)),
            ]
        )
        calls = [
            search_jobs.args_schema.model_validate(call["args"])
            for call in response.tool_calls
            if call["name"] == search_jobs.name
        ]
        if not calls or any(call.title not in titles or call.page not in pages for call in calls):
            raise ValueError("Missing or invalid search call")
        return list(dict.fromkeys((c.title, c.page) for c in calls))[:4]

    calls = await models.invoke(choose)
    for title, page in calls:
        try:
            await search_jobs.ainvoke({"title": title, "page": page})
        except Exception:
            notes.append(f"Jobs provider unavailable for {title}, page {page}.")
        if len(results) >= remaining:
            break
    return results, notes
