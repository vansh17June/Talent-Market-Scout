import asyncio
import logging
import sys

import httpx
from langgraph.types import Command
from psycopg.types.json import Jsonb

from talent_scout.agent.graph import build_graph
from talent_scout.config import settings
from talent_scout.db.database import open_db
from talent_scout.schemas import Request


async def execute(db, client, config, run):
    run_id = str(run["id"])
    graph = build_graph(db, client, config, run_id)
    options = {
        "configurable": {"thread_id": run_id},
        "max_concurrency": config.max_parallel_batches,
    }
    snapshot = await graph.aget_state(options)
    pending = snapshot.interrupts
    # Recover the latest checkpoint if a worker exited before updating the run row.
    if not snapshot.values and not snapshot.next:
        action = {"request": Request.model_validate(run["request"]), "notes": []}
    elif pending:
        if not run["reply"] or run["reply"]["pause_id"] != pending[0].id:
            return snapshot
        action = Command(resume=run["reply"]["value"])
    elif not snapshot.next:
        return snapshot
    else:
        action = None
    await graph.ainvoke(action, options, durability="sync")
    return await graph.aget_state(options)


async def process_one(db, client, config):
    # Keep the session lock through inference, with no open database transaction.
    async with db.pool.connection() as conn:
        cursor = await conn.execute("""
            SELECT id FROM runs WHERE status IN ('queued','running')
            ORDER BY updated_at LIMIT 100""")
        candidates = await cursor.fetchall()
        for candidate in candidates:
            key = str(candidate["id"])
            lock = await conn.execute(
                "SELECT pg_try_advisory_lock(hashtextextended(%s,0)) AS ok", (key,)
            )
            if not (await lock.fetchone())["ok"]:
                continue
            try:
                claimed = await conn.execute(
                    """
                    UPDATE runs SET status='running', updated_at=now()
                    WHERE id=%s AND status IN ('queued','running') RETURNING *""",
                    (key,),
                )
                run = await claimed.fetchone()
                if not run:
                    continue
                try:
                    snapshot = await execute(db, client, config, run)
                    if snapshot.interrupts:
                        pause = snapshot.interrupts[0]
                        await conn.execute(
                            """
                            UPDATE runs SET status='waiting',pause=%s,reply=NULL,updated_at=now()
                            WHERE id=%s""",
                            (Jsonb({"id": pause.id, **pause.value}), key),
                        )
                    else:
                        brief = snapshot.values["brief"]
                        await conn.execute(
                            """
                            UPDATE runs SET status='completed',brief=%s,reply=NULL,updated_at=now()
                            WHERE id=%s""",
                            (Jsonb(brief.model_dump(mode="json")), key),
                        )
                except Exception as exc:
                    logging.error("Run %s failed in %s", key, type(exc).__name__)
                    await conn.execute(
                        """
                        UPDATE runs SET status='failed',error=%s,updated_at=now() WHERE id=%s""",
                        ("The run could not finish. Check worker logs and provider settings.", key),
                    )
                return True
            finally:
                await conn.execute("SELECT pg_advisory_unlock(hashtextextended(%s,0))", (key,))
    return False


async def main():
    config = settings()
    async with open_db(config) as db, httpx.AsyncClient() as client:
        while True:
            if not await process_one(db, client, config):
                await asyncio.sleep(1)


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
