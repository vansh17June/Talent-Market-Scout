import json

from talent_scout.schemas import Brief


def markdown(brief: Brief):
    m = brief.metrics
    lines = ["# Talent market brief", ""]
    if brief.demo:
        lines.extend(["**Demo · synthetic listings**", ""])
    lines.extend(
        [
            " ".join(brief.summary),
            "",
            f"**{brief.outlook}** — {brief.reason}",
            "",
            "## Findings",
            "",
        ]
    )
    for item in brief.insights:
        lines.append(f"- {item.text} ({item.confidence} confidence, n={item.count})")
    employers = ", ".join(f"{k} ({v})" for k, v in m["employers"].items())
    disclosure = f"{m['disclosure_pct']}%" if m["postings"] else "unavailable"
    band = "Insufficient data"
    if brief.salary_band:
        lo, hi = brief.salary_band
        band = f"{brief.currency} {lo:,.0f} – {hi:,.0f}"
    lines.extend(
        [
            "",
            f"Top employers: {employers or 'Unavailable'}",
            "",
            f"Pay disclosed: {m['disclosed']} of {m['postings']} ({disclosure})",
            "",
            "## Recommendations",
            "",
            f"- Title: {brief.suggested_title}",
            f"- Annual salary band (middle 50%): {band}",
            f"- Lead skills: {', '.join(brief.top_skills) or 'Insufficient data'}",
            "",
            "## Run notes",
            "",
        ]
    )
    lines.extend(f"- {note}" for note in brief.run_notes)
    lines.extend(["", "## Sources", ""])
    for source in brief.sources:
        label = f"- {source['id']} · {source['title']} · {source['company']}"
        lines.append(f"{label} · {source['url']}" if source["url"] else label)
    return "\n".join(lines) + "\n"


def render(brief, fmt):
    if fmt == "json":
        return json.dumps(brief.model_dump(mode="json"), indent=2, ensure_ascii=False)
    return markdown(brief)
