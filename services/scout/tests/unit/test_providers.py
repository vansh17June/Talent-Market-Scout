from datetime import date

import httpx
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_groq import ChatGroq

from talent_scout.agent.models import Models
from talent_scout.config import Settings
from talent_scout.jobs.provider import parse_job, request_json
from talent_scout.schemas import Clarification


async def test_groq_schema_failure_uses_fallback(monkeypatch):
    called = []

    async def respond(self, messages, **kwargs):
        called.append(self.model_name)
        assert kwargs["tools"][0]["function"]["name"] == "Clarification"
        args = {"role": "Data Analyst", "location": "Bangalore"}
        if len(called) > 1:
            args["questions"] = []
        message = AIMessage(
            content="", tool_calls=[{"name": "Clarification", "args": args, "id": "test"}]
        )
        return ChatResult(generations=[ChatGeneration(message=message)])

    monkeypatch.setattr(ChatGroq, "_agenerate", respond)
    config = Settings(
        _env_file=None,
        database_url="test",
        internal_api_secret="z" * 32,
        demo_mode=False,
        groq_api_key="test",
        adzuna_app_key="test",
        adzuna_app_id="test",
        max_llm_retries=0,
    )
    result = await Models(config).structured(Clarification, "Check this request", {})
    assert result.questions == []
    assert called == [config.groq_model, config.groq_fallback_model]


async def test_rate_limit_and_timeout_recovery():
    attempts = []

    def provider(request):
        attempts.append(request.url)
        if len(attempts) == 1:
            raise httpx.ReadTimeout("timed out")
        if len(attempts) == 2:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(200, json={"results": []})

    async with httpx.AsyncClient(transport=httpx.MockTransport(provider)) as client:
        assert await request_json(client, "https://example.org/", {}) == {"results": []}
    assert len(attempts) == 3


def test_predicted_salary_is_excluded():
    posting = parse_job(
        {
            "id": 1,
            "title": "Analyst",
            "location": {"display_name": "London"},
            "redirect_url": "https://example.org/jobs/1",
            "created": date.today().isoformat(),
            "salary_min": 40000,
            "salary_is_predicted": "1",
        },
        "gb",
    )
    assert posting.low is None and posting.high is None
