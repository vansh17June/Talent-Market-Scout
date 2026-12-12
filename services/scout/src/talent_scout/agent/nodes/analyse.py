from talent_scout.agent.models import ModelFailure
from talent_scout.analysis.metrics import measure
from talent_scout.jobs.provider import exchange_rate
from talent_scout.schemas import CURRENCIES, Batch, Brief, Narrative


async def extract(jobs, models):
    if models.config.demo_mode:
        return {"skills": {j.id: j.description.split(", ") for j in jobs}, "signals": []}

    def validate(batch):
        if sorted(f.id for f in batch.findings) != sorted(j.id for j in jobs):
            raise ValueError("Incomplete set of posting IDs")

    try:
        result = await models.structured(
            Batch,
            "Extract explicitly requested skills once per job, using exact posting IDs. "
            "Return empty skills when unknown. Summarize demand by employer and recency and "
            "pay availability qualitatively. Never estimate missing pay.",
            [j.model_dump(mode="json", exclude={"url"}) for j in jobs],
            validate,
        )
        return {
            "skills": {f.id: f.skills for f in result.findings},
            "signals": [result.demand_signal, result.pay_signal],
        }
    except ModelFailure:
        return {"skills": {}, "signals": []}


async def compose(state, jobs, models, client):
    req, plan = state["request"], state["plan"]
    settings = models.config
    notes = list(state["notes"])
    source = CURRENCIES[req.country]
    rate = 1
    if jobs and source != req.currency:
        try:
            if settings.demo_mode:
                rate = None
                notes.append("Demo omits FX conversion. Choose local currency for pay figures.")
            else:
                rate, note = await exchange_rate(client, source, req.currency)
                notes.append(note)
        except Exception:
            rate = None
            notes.append("Conversion unavailable. Incompatible salaries excluded.")
    findings = {}
    signals = []
    for batch in state.get("batches", {}).values():
        findings.update(batch["skills"])
        signals.extend(batch["signals"])
    metrics, insights = measure(jobs, findings, rate, req.currency)
    n = len(jobs)
    if n < min(plan.target, settings.min_postings):
        notes.append("Limited sample. Treat conclusions as tentative.")
    notes.extend(f"Q: {pair['question']} A: {pair['answer']}" for pair in state.get("history", []))
    notes.extend(
        [
            f"Approved titles: {', '.join(plan.titles)}. Location: {plan.location}, {req.country.upper()}.",
            f"Analysed {n} unique listings. Skills processed for {len(findings)}.",
            "Pay uses annual range midpoints or available endpoints. Hourly pay assumes 2,080 hours per year. Predicted pay excluded.",
            "Demand reflects sampled jobs. Candidate availability is unknown.",
        ]
    )
    if not metrics["middle_50"]:
        notes.append("Fewer than three comparable salaries. No recommended salary band.")
    if len(findings) < n:
        notes.append("One or more batches failed extraction. Skill evidence is partial.")
    narrative = Narrative(
        summary=[
            f"The search found {n} matching listings for {plan.location}."[:160],
            "Review the evidence and coverage before setting a hiring budget.",
        ],
        suggested_title=plan.titles[0],
        outlook="Competitive",
        reason="Provisional planning assumption. Evidence is insufficient to classify competition.",
    )
    if n and not settings.demo_mode:
        try:
            narrative = await models.structured(
                Narrative,
                "Write a 2-3 sentence client brief in the summary list. Suggest an approved title "
                "and choose one hiring outlook with a short, cautious reason. Rely on the measured "
                "metrics. Use qualitative wording without numeric claims. Never infer candidate supply.",
                {"plan": plan.model_dump(), "metrics": metrics, "signals": signals[:16]},
            )
        except ModelFailure:
            notes.append("Model composition failed. Used a conservative template.")
    elif settings.demo_mode:
        notes.insert(
            0, "Synthetic example for workflow testing. All companies and pay are fictional."
        )
    if narrative.suggested_title not in plan.titles:
        narrative.suggested_title = plan.titles[0]
    return Brief(
        **narrative.model_dump(),
        location=plan.location,
        insights=insights,
        salary_band=metrics["middle_50"],
        top_skills=list(metrics["skills"])[:5],
        currency=req.currency,
        metrics=metrics,
        run_notes=notes,
        demo=settings.demo_mode,
        sources=[
            {
                "id": job.id,
                "title": job.title,
                "company": job.company,
                "url": job.url,
                "posted": job.posted.isoformat(),
                "location": job.location,
                "min": str(job.low or ""),
                "max": str(job.high or ""),
                "period": job.period,
                "currency": job.currency,
            }
            for job in jobs
        ],
    )
