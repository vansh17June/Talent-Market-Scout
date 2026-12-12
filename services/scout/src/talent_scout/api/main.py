import asyncio
import sys
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from uuid import UUID, uuid4

import jwt
import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from psycopg.types.json import Jsonb

from talent_scout.analysis.render import render
from talent_scout.config import settings
from talent_scout.db.database import open_db
from talent_scout.schemas import CURRENCIES, Brief, Preferences, Reply
from talent_scout.schemas import Request as HiringRequest


@asynccontextmanager
async def lifespan(app):
    async with open_db(settings()) as db:
        app.state.db = db
        yield


app = FastAPI(lifespan=lifespan)


def identity(authorization: Annotated[str, Header()] = ""):
    try:
        claims = jwt.decode(
            authorization.removeprefix("Bearer "),
            settings().internal_api_secret.get_secret_value(),
            algorithms=["HS256"],
            audience="scout",
            issuer="scout-web",
            options={"require": ["sub", "exp", "iat"]},
        )
        if claims["sub"].startswith("demo:") and not settings().demo_mode:
            raise HTTPException(403, "Demo access disabled")
        return claims["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Sign in required")


Owner = Annotated[str, Depends(identity)]


@app.get("/health")
async def health():
    return {"status": "ok", "demo": settings().demo_mode}


@app.get("/me/preferences")
async def preferences(request: Request, owner: Owner):
    return await request.app.state.db.preferences(owner)


@app.patch("/me/preferences")
async def save(request: Request, owner: Owner, body: Preferences):
    return await request.app.state.db.preferences(owner, body)


@app.delete("/me/preferences")
async def clear(request: Request, owner: Owner):
    return await request.app.state.db.preferences(owner, Preferences())


@app.post("/runs", status_code=202)
async def create(request: Request, owner: Owner, body: HiringRequest):
    db = request.app.state.db
    saved = await db.preferences(owner)
    body.currency = body.currency or saved.currency or CURRENCIES[body.country]
    run_id = uuid4()
    async with db.pool.connection() as conn:
        await conn.execute(
            "INSERT INTO runs(id,owner,request) VALUES(%s,%s,%s)",
            (run_id, owner, Jsonb(body.model_dump())),
        )
    return {"id": run_id}


@app.get("/runs")
async def history(request: Request, owner: Owner, offset: int = Query(0, ge=0)):
    async with request.app.state.db.pool.connection() as conn:
        cursor = await conn.execute(
            """
            SELECT id,request,status,created_at FROM runs WHERE owner=%s
            ORDER BY created_at DESC,id LIMIT 20 OFFSET %s""",
            (owner, offset),
        )
        return await cursor.fetchall()


@app.get("/runs/{run_id}")
async def detail(request: Request, owner: Owner, run_id: UUID):
    async with request.app.state.db.pool.connection() as conn:
        cursor = await conn.execute(
            """
            SELECT id,request,status,created_at,pause,brief,error FROM runs
            WHERE id=%s AND owner=%s""",
            (run_id, owner),
        )
        run = await cursor.fetchone()
        if not run:
            raise HTTPException(404, "Run unavailable")
        return run


@app.post("/runs/{run_id}/resume", status_code=202)
async def resume(request: Request, owner: Owner, run_id: UUID, body: Reply):
    async with request.app.state.db.pool.connection() as conn, conn.transaction():
        cursor = await conn.execute(
            """
            SELECT status,pause FROM runs WHERE id=%s AND owner=%s FOR UPDATE""",
            (run_id, owner),
        )
        run = await cursor.fetchone()
        if not run:
            raise HTTPException(404, "Run unavailable")
        pause = run["pause"]
        if run["status"] != "waiting" or not pause or body.pause_id != pause["id"]:
            raise HTTPException(409, "This step has already changed. Refresh the run.")
        if pause["kind"] == "clarify":
            if body.plan or len(body.answers or []) != len(pause["questions"]):
                raise HTTPException(422, "Answer each question")
            value = body.answers
        else:
            if body.answers or not body.plan:
                raise HTTPException(422, "Review the plan before proceeding")
            value = body.plan.model_dump()
        await conn.execute(
            """
            UPDATE runs SET reply=%s,pause=NULL,status='queued',updated_at=now() WHERE id=%s""",
            (Jsonb({"pause_id": body.pause_id, "value": value}), run_id),
        )
    return {"id": run_id}


@app.get("/runs/{run_id}/export")
async def export(request: Request, owner: Owner, run_id: UUID, format: Literal["json", "md"]):
    run = await detail(request, owner, run_id)
    if not run["brief"]:
        raise HTTPException(409, "Brief is still pending")
    return Response(
        render(Brief.model_validate(run["brief"]), format),
        media_type="application/json" if format == "json" else "text/markdown",
        headers={"Content-Disposition": f'attachment; filename="scout-{run_id}.{format}"'},
    )


if __name__ == "__main__":
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8000))
    factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(server.serve(), loop_factory=factory)
