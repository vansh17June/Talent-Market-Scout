import asyncio
import os
import sys
import time
from pathlib import Path
from uuid import uuid4

import httpx
import jwt
import pytest

from talent_scout.api.main import app
from talent_scout.config import settings
from talent_scout.worker.main import process_one


def test_end_to_end(monkeypatch):
    dsn = os.getenv("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Set TEST_DATABASE_URL to an isolated PostgreSQL test database")
    monkeypatch.setenv("DATABASE_URL", dsn)
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("INTERNAL_API_SECRET", uuid4().hex)
    settings.cache_clear()
    try:
        if sys.platform == "win32":
            asyncio.run(scenario(), loop_factory=asyncio.SelectorEventLoop)
        else:
            asyncio.run(scenario())
    finally:
        settings.cache_clear()


def token():
    now = int(time.time())
    signed = jwt.encode(
        {
            "sub": f"demo:{uuid4()}",
            "exp": now + 180,
            "iat": now,
            "iss": "scout-web",
            "aud": "scout",
        },
        settings().internal_api_secret.get_secret_value(),
        algorithm="HS256",
    )
    return {"Authorization": "Bearer " + signed}


async def scenario():
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as api,
    ):
        db = app.state.db
        owner, other = token(), token()
        assert (await api.get("/runs")).status_code == 401
        assert (
            await api.patch("/me/preferences", headers=owner, json={"currency": "INR"})
        ).status_code == 200
        assert (await api.get("/me/preferences", headers=other)).json()["currency"] is None
        for role, location, country, sample in [
            ("Data Analyst", "Bangalore", "in", "clear-request"),
            ("Engineer", "Texas", "us", "ambiguous-request"),
        ]:
            payload = {"role": role, "location": location, "country": country}
            if country == "us":
                payload["currency"] = "USD"
            created = await api.post("/runs", json=payload, headers=owner)
            url = "/runs/" + created.json()["id"]
            assert (await api.get(url, headers=other)).status_code == 404
            await process_one(db, api, settings())
            run = (await api.get(url, headers=owner)).json()
            assert run["status"] == "waiting", run
            pause = run["pause"]
            if role == "Engineer":
                assert pause["kind"] == "clarify"
                reply = {"pause_id": pause["id"], "answers": ["Software Engineer", "Austin, Texas"]}
                assert (
                    await api.post(url + "/resume", headers=other, json=reply)
                ).status_code == 404
                assert (
                    await api.post(url + "/resume", headers=owner, json=reply)
                ).status_code == 202
                assert (
                    await api.post(url + "/resume", headers=owner, json=reply)
                ).status_code == 409
                await process_one(db, api, settings())
                pause = (await api.get(url, headers=owner)).json()["pause"]
            assert pause["kind"] == "plan"
            reply = {"pause_id": pause["id"], "plan": pause["plan"]}
            assert (await api.post(url + "/resume", headers=owner, json=reply)).status_code == 202
            await process_one(db, api, settings())
            result = (await api.get(url, headers=owner)).json()
            assert result["status"] == "completed", result
            assert result["brief"]["metrics"]["skills_analyzed"] == 12
            assert result["brief"]["currency"] == ("USD" if country == "us" else "INR")
            for fmt in ("json", "md"):
                export = await api.get(url + "/export?format=" + fmt, headers=owner)
                assert export.status_code == 200
                if os.getenv("WRITE_DEMO_SAMPLES") == "1":
                    path = Path(__file__).resolve().parents[4] / "samples" / sample
                    (path / f"brief.{fmt}").write_bytes(export.content)
        assert (await api.get("/me/preferences", headers=owner)).json()["currency"] == "INR"
        await api.delete("/me/preferences", headers=owner)
        assert (await api.get("/me/preferences", headers=owner)).json()["currency"] is None
