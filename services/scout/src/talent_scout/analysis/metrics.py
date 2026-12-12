from collections import Counter, defaultdict
from datetime import date
from statistics import median

from talent_scout.schemas import Insight

ALIASES = {
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "js": "JavaScript",
    "javascript": "JavaScript",
    "react.js": "React",
    "reactjs": "React",
    "nodejs": "Node.js",
    "ms excel": "Excel",
    "microsoft excel": "Excel",
}


def salary(job):
    if job.period == "unknown" or (job.low and job.high and job.high < job.low):
        return None
    values = [value for value in (job.low, job.high) if value and value > 0]
    if values:
        return median(values) * (2080 if job.period == "hour" else 1)


def percentile(sorted_values, fraction):
    pos = (len(sorted_values) - 1) * fraction
    left = int(pos)
    right = min(left + 1, len(sorted_values) - 1)
    return round(
        sorted_values[left] + (sorted_values[right] - sorted_values[left]) * (pos - left), 2
    )


def insight(topic, text, ids, total):
    size = len(ids)
    confidence = "Low"
    if size >= 30 and size >= 0.5 * total:
        confidence = "High"
    elif size >= 8 and size >= 0.2 * total:
        confidence = "Medium"
    return Insight(topic=topic, text=text, count=size, confidence=confidence, evidence_ids=ids)


def measure(jobs, findings, rate, currency):
    ids = [job.id for job in jobs]
    total = len(ids)
    employers = Counter(job.company for job in jobs if job.company != "Unknown")
    recent = sum(0 <= (date.today() - job.posted).days < 7 for job in jobs)
    pay = {}
    skills = defaultdict(set)
    labels = {}
    for job in jobs:
        value = salary(job)
        if value and rate:
            pay[job.id] = value * rate
        for raw in findings.get(job.id, []):
            label = ALIASES.get(raw.casefold(), raw)
            key = label.casefold()
            labels.setdefault(key, label)
            skills[key].add(job.id)

    disclosed = sum(bool(job.low or job.high) for job in jobs)
    values = sorted(pay.values())
    band = [percentile(values, f) for f in (0.25, 0.75)] if len(values) >= 3 else None
    midpoint = round(median(values), 2) if values else None
    popular = sorted(skills, key=lambda key: (-len(skills[key]), key))[:8]
    metrics = {
        "postings": total,
        "recent_7d": recent,
        "employers": dict(employers.most_common(5)),
        "salary_count": len(pay),
        "disclosed": disclosed,
        "disclosure_pct": round(100 * disclosed / total, 1) if total else None,
        "median": midpoint,
        "middle_50": band,
        "skills": {labels[k]: len(skills[k]) for k in popular},
        "skills_analyzed": len(findings),
    }
    insights = [
        insight(
            "Demand",
            f"{total} relevant listings, including {recent} from the last seven days.",
            ids,
            total,
        )
    ]
    pay_text = (
        f"Annual median of {currency} {midpoint:,.0f}."
        if values
        else "No comparable salary observations."
    )
    insights.append(insight("Pay", pay_text, list(pay), total))
    for key in popular:
        insights.append(
            insight(
                "Skill",
                f"{labels[key]} appears in {len(skills[key])} listings.",
                sorted(skills[key]),
                total,
            )
        )
    return metrics, insights
