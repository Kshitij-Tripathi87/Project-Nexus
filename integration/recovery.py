"""Disposable database checks. The test administrator is local to run_pg.py."""

from io import BytesIO
from pathlib import Path
from uuid import uuid4

import asyncpg

MIGRATIONS = Path(__file__).resolve().parents[1] / "nexus/migrations"
TABLES = (
    "bindings",
    "read_grants",
    "governance",
    "trace_reviews",
    "missions",
    "delivery",
    "integration_events",
    "response_events",
    "candidates",
    "delivery_gaps",
    "plans",
    "shadow_records",
    "events",
    "outbox",
    "observations",
    "mission_steps",
    "engine_refs",
    "evidence_refs",
    "attention",
    "usage_ledger",
    "idempotency",
    "inbox",
    "deliveries",
    "exports",
    "dispatch_grants",
    "isolation_receipts",
    "qa_records",
    "demo_customers",
    "demo_receipts",
    "organizations", "connections", "resources", "users", "directory_groups", "directory_links",
    "memberships", "invitations", "login_attempts", "sessions", "job_sessions", "identity_audit", "directory_requests",
)


async def migrate(owner):
    async with owner.transaction():
        for path in sorted(MIGRATIONS.glob("*.sql")):
            await owner.execute(path.read_text(encoding="utf-8"))


async def upgrade(owner):
    # Retain a legacy row across upgrade and reapplication.
    t, b, m = uuid4(), uuid4(), uuid4()
    async with owner.transaction():
        await owner.execute((MIGRATIONS / "001_observation.sql").read_text())
        await owner.execute("SELECT set_config('nexus.tenant',$1,true)", str(t))
        await owner.execute(
            "INSERT INTO nexus.bindings VALUES($1,$2,$3,$4,$5,'{}','upgrade',NULL)",
            t,
            b,
            uuid4(),
            uuid4(),
            uuid4(),
        )
        await owner.execute(
            "INSERT INTO nexus.missions VALUES($1,$2,$3,'upgrade','Legacy',1,'cancelled')",
            t,
            m,
            b,
        )
        await owner.execute(
            "INSERT INTO nexus.events(tenant,mission,seq,actor,kind,detail) VALUES($1,$2,1,$3,'cancelled','{}')",
            t,
            m,
            uuid4(),
        )
    for _ in range(2):
        await migrate(owner)
        async with owner.transaction():
            await owner.execute("SELECT set_config('nexus.tenant',$1,true)", str(t))
            event_id = await owner.fetchval(
                "SELECT event_id FROM nexus.events WHERE mission=$1", m
            )
            assert event_id
            if _ == 0:
                first_id = event_id
            assert event_id == first_id
    print("Nexus upgrade and migration replay passed")


async def restore(port, password):
    args = {"host": "127.0.0.1", "port": port, "user": "postgres", "password": password}
    src = await asyncpg.connect(database="nexus_test", **args)
    try:
        await src.execute("CREATE DATABASE nexus_restore OWNER nexus_owner")
        owner = await asyncpg.connect(
            database="nexus_restore", **{**args, "user": "nexus_owner"}
        )
        try:
            await migrate(owner)
        finally:
            await owner.close()
        dst = await asyncpg.connect(database="nexus_restore", **args)
        try:
            for table in TABLES:
                buf = BytesIO()
                await src.copy_from_table(
                    table, schema_name="nexus", output=buf, format="binary"
                )
                buf.seek(0)
                await dst.copy_to_table(
                    table, schema_name="nexus", source=buf, format="binary"
                )
                query = f"SELECT to_jsonb(t) FROM nexus.{table} t ORDER BY 1"
                assert await src.fetch(query) == await dst.fetch(query), table
            assert await dst.fetchval("""SELECT count(*) FROM pg_class WHERE relnamespace='nexus'::regnamespace
                AND relkind='r' AND relrowsecurity AND relforcerowsecurity""") == len(
                TABLES
            )
            print(
                "Nexus fresh schema and logical restore passed for",
                len(TABLES),
                "tables",
            )
        finally:
            await dst.close()
    finally:
        await src.close()
