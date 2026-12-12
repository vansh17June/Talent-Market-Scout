from langgraph.types import interrupt

from talent_scout.agent.models import ModelFailure
from talent_scout.schemas import Clarification, Plan


async def assess(state, models):
    request = state["request"]
    history = state.get("history", [])
    notes = list(state["notes"])
    if len(history) >= 6:
        notes.append("Clarification limit reached. Verify the location and titles before approval.")
        return {"questions": [], "notes": notes}
    if not models.config.demo_mode:
        try:
            decision = await models.structured(
                Clarification,
                "Resolve role and location using all answers. Ask 1 to 3 concrete questions only for "
                "material ambiguity like Engineer or an unspecified city vs statewide scope. "
                "Return [] if clear. Keep named cities and explicit region choices. Never invent answers.",
                {"request": request.model_dump(), "history": history},
            )
            return {
                "request": request.model_copy(
                    update={"role": decision.role, "location": decision.location}
                ),
                "questions": decision.questions,
            }
        except ModelFailure:
            notes.append("Clarified using local rules after a model failure.")
    changes = {}
    for entry in history:
        key = "role" if "role" in entry["question"] else "location"
        if entry["answer"].lower() not in {"any", "yes", "no", "unsure", "idk"}:
            changes[key] = entry["answer"]
    request = request.model_copy(update=changes)
    questions = []
    if request.role.lower() in {
        "engineer",
        "developer",
        "analyst",
        "manager",
        "designer",
        "any",
        "unknown",
    }:
        questions.append("Which specific role do you mean, for example Software Engineer?")
    if request.location.lower() in {"texas", "california", "anywhere", "any", "unknown"}:
        questions.append("Which city or region should we cover? You can specify statewide.")
    return {"request": request, "questions": questions, "notes": notes}


def clarify(state):
    answers = interrupt({"kind": "clarify", "questions": state["questions"]})
    history = state.get("history", []) + [
        {"question": q, "answer": a} for q, a in zip(state["questions"], answers, strict=True)
    ]
    return {"history": history}


async def plan_search(state, models):
    req = state["request"]
    notes = list(state["notes"])
    plan = Plan(
        titles=[req.role],
        location=req.location,
        days=30,
        max_days=60,
        target=models.config.target_postings,
    )
    if not models.config.demo_mode:
        try:
            plan = await models.structured(
                Plan,
                "Plan an Adzuna job search. Start with the supplied role. Include up to three close "
                "title variants, the exact location, target provided and reasonable initial and "
                "expanded windows in days. Preserve the requested discipline.",
                {"request": req.model_dump(), "defaults": plan.model_dump()},
            )
            plan = plan.model_copy(
                update={"location": req.location, "target": models.config.target_postings}
            )
        except ModelFailure:
            notes.append("Used a single-title plan because the planning model was unavailable.")
    return {"plan": plan, "notes": notes}


def approve(state):
    edited = interrupt(
        {
            "kind": "plan",
            "plan": state["plan"].model_dump(),
            "request": state["request"].model_dump(),
        }
    )
    return {"plan": Plan.model_validate(edited)}
