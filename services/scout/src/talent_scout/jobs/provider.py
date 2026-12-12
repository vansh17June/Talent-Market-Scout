import asyncio
from datetime import date, timedelta

import httpx
from pydantic import ValidationError

from talent_scout.schemas import CURRENCIES, Posting


def parse_job(raw, country):
    disclosed = str(raw.get("salary_is_predicted", 0)) in ("0", "False")
    url = raw["redirect_url"]
    if not url.startswith(("https://", "http://")):
        raise ValueError("Invalid listing link")
    return Posting(
        id=str(raw["id"]),
        title=raw["title"],
        location=raw["location"]["display_name"],
        company=(raw.get("company") or {}).get("display_name") or "Unknown",
        posted=raw["created"][:10],
        description=(raw.get("description") or "")[:1200],
        low=raw.get("salary_min") if disclosed else None,
        high=raw.get("salary_max") if disclosed else None,
        currency=CURRENCIES[country],
        url=url,
        period={"annual": "year", "year": "year", "hourly": "hour", "hour": "hour"}.get(
            str(raw.get("salary_period", "year")).lower(), "unknown"
        ),
    )


async def request_json(client, url, params):
    for attempt in range(3):
        try:
            response = await client.get(url, params=params, timeout=12)
            if response.status_code != 429 and response.status_code < 500:
                response.raise_for_status()
                return response.json()
            delay = int(response.headers.get("Retry-After", 2**attempt))
            if delay > 15:
                break
        except httpx.TransportError:
            delay = 2**attempt
        if attempt < 2:
            await asyncio.sleep(delay)
    raise RuntimeError("Provider unavailable")


async def fetch_jobs(client, settings, request, title, location, days, page):
    result = await request_json(
        client,
        f"https://api.adzuna.com/v1/api/jobs/{request.country}/search/{page}",
        {
            "app_id": settings.adzuna_app_id,
            "app_key": settings.adzuna_app_key.get_secret_value(),
            "what": title,
            "where": location,
            "max_days_old": days,
            "results_per_page": 50,
            "sort_by": "date",
        },
    )
    jobs = []
    for item in result["results"]:
        try:
            jobs.append(parse_job(item, request.country))
        except (KeyError, TypeError, ValueError, AttributeError, ValidationError):
            continue
    return jobs, len(result["results"]) - len(jobs)


async def exchange_rate(client, source, target):
    if source == target:
        return 1, "No conversion required."
    data = await request_json(
        client, "https://api.frankfurter.dev/v1/latest", {"base": source, "symbols": target}
    )
    rate = float(data["rates"][target])
    if not 0 < rate < 1e6:
        raise ValueError("Invalid exchange rate")
    return rate, f"Frankfurter rate on {data['date']}: 1 {source} = {rate} {target}."


def demo_jobs(request, plan):
    data_role = "analyst" in request.role.lower()
    skills = (
        ["SQL", "Python", "Tableau", "Excel"]
        if data_role
        else ["Python", "PostgreSQL", "Docker", "AWS"]
    )
    currency = CURRENCIES[request.country]
    base = 800000 if currency == "INR" else 80000
    jobs = []
    for index in range(min(plan.target, 12)):
        salary = base * (1 + index / 20) if index % 4 else None
        jobs.append(
            Posting(
                id=f"example-{index + 1}",
                title=plan.titles[0],
                company=f"Example employer {index % 5 + 1}",
                location=plan.location,
                description=", ".join(skills[: 2 + index % 3]),
                posted=date.today() - timedelta(days=index % plan.days),
                low=salary,
                high=salary,
                currency=currency,
                url="",
            )
        )
    return jobs
