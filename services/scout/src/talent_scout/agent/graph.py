from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from talent_scout.agent.models import ModelFailure, Models
from talent_scout.agent.nodes.analyse import compose, extract
from talent_scout.agent.nodes.intake import approve, assess, clarify, plan_search
from talent_scout.agent.state import BatchState, ScoutState
from talent_scout.jobs.provider import demo_jobs
from talent_scout.jobs.tool import deduplicate, search


def build_graph(db, client, config, run_id):
    models = Models(config)
    graph = StateGraph(ScoutState)

    async def intake(state: ScoutState):
        return await assess(state, models)

    async def plan(state: ScoutState):
        return await plan_search(state, models)

    async def gather(state: ScoutState):
        req, approved = state["request"], state["plan"]
        existing = await db.load_jobs(run_id, state.get("posting_ids", []))
        notes = list(state["notes"])
        if config.demo_mode:
            jobs = demo_jobs(req, approved)
        else:
            try:
                jobs, log = await search(
                    models,
                    client,
                    req,
                    approved,
                    state.get("attempt", 0),
                    approved.target - len(existing),
                )
                notes.extend(log)
            except ModelFailure:
                jobs = []
                notes.append("No valid search call returned by the model.")
        combined = list(deduplicate(existing + jobs))[: approved.target]
        await db.save_jobs(run_id, combined)
        return {"posting_ids": [job.id for job in combined], "notes": notes}

    def route_search(state):
        if (
            not config.demo_mode
            and state.get("attempt", 0) < 2
            and len(state["posting_ids"]) < min(config.min_postings, state["plan"].target)
        ):
            return "broaden"
        return "dispatch"

    def dispatch(state):
        ids = state["posting_ids"]
        size = config.batch_size
        if not ids:
            return "compose"
        return [
            Send(
                "analyse",
                {
                    "ids": ids[start : start + size],
                    "batch_id": str(start),
                    "request": state["request"],
                },
            )
            for start in range(0, len(ids), size)
        ]

    async def analyse(state: BatchState):
        jobs = await db.load_jobs(run_id, state["ids"])
        return {"batches": {state["batch_id"]: await extract(jobs, models)}}

    async def finalize(state: ScoutState):
        jobs = await db.load_jobs(run_id, state["posting_ids"])
        return {"brief": await compose(state, jobs, models, client)}

    graph.add_node("intake", intake)
    graph.add_node("clarify", clarify)
    graph.add_node("plan", plan)
    graph.add_node("approve", approve)
    graph.add_node("search", gather)
    graph.add_node("broaden", lambda s: {"attempt": s.get("attempt", 0) + 1})
    graph.add_node("dispatch", lambda s: {})
    graph.add_node("analyse", analyse)
    graph.add_node("compose", finalize)
    graph.add_edge(START, "intake")
    graph.add_conditional_edges(
        "intake", lambda s: "clarify" if s["questions"] else "plan", ["clarify", "plan"]
    )
    graph.add_edge("clarify", "intake")
    graph.add_edge("plan", "approve")
    graph.add_edge("approve", "search")
    graph.add_conditional_edges("search", route_search, ["broaden", "dispatch"])
    graph.add_edge("broaden", "search")
    graph.add_conditional_edges("dispatch", dispatch, ["analyse", "compose"])
    graph.add_edge("analyse", "compose")
    graph.add_edge("compose", END)
    return graph.compile(checkpointer=db.saver, store=db.store)
