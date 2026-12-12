from datetime import date

import httpx
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command

from talent_scout.agent.graph import build_graph
from talent_scout.agent.models import Models
from talent_scout.config import Settings
from talent_scout.schemas import Batch, Clarification, Narrative, Plan, Request


class MemoryDB:
    def __init__(self):
        self.saver = InMemorySaver()
        self.store = InMemoryStore()
        self.rows = {}

    async def load_jobs(self, run_id, ids):
        return [self.rows[key] for key in ids]

    async def save_jobs(self, run_id, jobs):
        self.rows.update((j.id, j) for j in jobs)


class Model:
    def bind_tools(self, tools, tool_choice):
        assert tools[0].name == tool_choice == "search_jobs"
        return self

    async def ainvoke(self, messages):
        import json

        data = json.loads(messages[1][1])
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "search_jobs",
                    "args": {"title": data["titles"][0], "page": p},
                    "id": str(p),
                }
                for p in data["allowed_pages"][:4]
            ],
        )


async def test_tool_loop_and_parallel_batches(monkeypatch):
    config = Settings(
        database_url="postgresql://test",
        internal_api_secret="x" * 32,
        groq_api_key="test",
        adzuna_app_id="test",
        adzuna_app_key="test",
        demo_mode=False,
        target_postings=250,
        min_postings=250,
    )
    windows = []

    def provider(request):
        windows.append(request.url.params["max_days_old"])
        start = int(request.url.path.split("/")[-1]) * 50
        if windows[-1] == "30":
            start += 300
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "id": i,
                        "title": request.url.params["what"],
                        "location": {"display_name": "London"},
                        "company": {"display_name": f"Firm {i}"},
                        "description": f"SQL role {i}",
                        "salary_min": 50000,
                        "salary_is_predicted": 1,
                        "created": date.today().isoformat(),
                        "redirect_url": f"https://example.org/{i}",
                    }
                    for i in range(start, start + 50)
                ]
            },
        )

    async def structured(self, schema, instruction, data, validate=None):
        if schema is Clarification:
            return Clarification(role="Analyst", location="London", questions=[])
        if schema is Plan:
            return Plan(
                titles=["Analyst", "Data Analyst"],
                location="London",
                days=10,
                max_days=30,
                target=250,
            )
        if schema is Batch:
            assert len(data) <= 10
            return Batch(
                findings=[{"id": j["id"], "skills": ["SQL"]} for j in data],
                demand_signal="Some openings",
                pay_signal="No pay",
            )
        return Narrative(
            summary=["Sample demand.", "Pay missing."],
            suggested_title="Analyst",
            outlook="Competitive",
            reason="Multiple employers.",
        )

    async def invoke(self, operation):
        return await operation(Model())

    monkeypatch.setattr(Models, "structured", structured)
    monkeypatch.setattr(Models, "invoke", invoke)
    async with httpx.AsyncClient(transport=httpx.MockTransport(provider)) as client:
        graph = build_graph(MemoryDB(), client, config, "test")
        options = {"configurable": {"thread_id": "test"}}
        first = await graph.ainvoke(
            {
                "request": Request(role="Analyst", location="London", country="gb", currency="GBP"),
                "notes": [],
            },
            options,
        )
        assert first["__interrupt__"][0].value["kind"] == "plan"
        final = await graph.ainvoke(Command(resume=first["plan"].model_dump()), options)
        assert final["attempt"] == 2
        assert windows[-1] == "30"
        assert final["brief"].metrics["postings"] == 250
        assert final["brief"].metrics["skills"] == {"SQL": 250}
        assert final["brief"].salary_band is None
