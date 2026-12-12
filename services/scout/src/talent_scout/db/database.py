from contextlib import asynccontextmanager
from pathlib import Path

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres import AsyncPostgresStore
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

from talent_scout.schemas import Posting, Preferences


class Database:
    def __init__(self, config):
        self.pool = AsyncConnectionPool(
            config.database_url.get_secret_value(),
            min_size=1,
            max_size=10,
            open=False,
            timeout=10,
            kwargs={"autocommit": True, "prepare_threshold": None, "row_factory": dict_row},
        )
        self.saver = AsyncPostgresSaver(self.pool)
        self.store = AsyncPostgresStore(self.pool)

    async def initialize(self):
        async with self.pool.connection() as conn:
            await conn.execute("SELECT pg_advisory_lock(1280121)")
            try:
                sql = Path(__file__).resolve().parents[3] / "migrations" / "001_runs.sql"
                await conn.execute(sql.read_text(encoding="utf8"))
                await self.saver.setup()
                await self.store.setup()
            finally:
                await conn.execute("SELECT pg_advisory_unlock(1280121)")

    async def preferences(self, owner, update=None):
        namespace = ("users", owner, "preferences")
        key = "market_brief_defaults"
        if update is not None:
            if update.currency:
                await self.store.aput(namespace, key, update.model_dump())
            else:
                await self.store.adelete(namespace, key)
            return update
        item = await self.store.aget(namespace, key)
        return Preferences.model_validate(item.value) if item else Preferences()

    async def save_jobs(self, run_id, jobs):
        if jobs:
            async with self.pool.connection() as conn, conn.transaction(), conn.cursor() as cursor:
                await cursor.executemany(
                    "INSERT INTO run_postings VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                    [(run_id, j.id, Jsonb(j.model_dump(mode="json"))) for j in jobs],
                )

    async def load_jobs(self, run_id, ids):
        if not ids:
            return []
        async with self.pool.connection() as conn:
            cursor = await conn.execute(
                "SELECT posting_id,data FROM run_postings WHERE run_id=%s AND posting_id=ANY(%s)",
                (run_id, ids),
            )
            indexed = {
                row["posting_id"]: Posting.model_validate(row["data"]) async for row in cursor
            }
            return [indexed[key] for key in ids]


@asynccontextmanager
async def open_db(config):
    db = Database(config)
    async with db.pool:
        await db.initialize()
        yield db
