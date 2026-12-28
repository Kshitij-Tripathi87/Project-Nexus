"""Operator-only commands for the first durable observation workflow."""

import argparse
import asyncio
import json
import os
from pathlib import Path
from uuid import UUID

import asyncpg
import httpx

from nexus.control import Conflict, Coordinator, Scope
from nexus.observe import Binding, Unavailable, origin


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    sub = root.add_subparsers(dest="command", required=True)
    sub.add_parser("register", help="Validate a trusted native binding").add_argument(
        "file", type=Path
    )
    sub.add_parser("revoke").add_argument("binding", type=UUID)
    new = sub.add_parser("create")
    new.add_argument("binding", type=UUID)
    new.add_argument("intent")
    new.add_argument("--key", required=True)
    for name in ("detail", "accept", "cancel"):
        p = sub.add_parser(name)
        p.add_argument("mission", type=UUID)
        if name != "detail":
            p.add_argument("--version", required=True, type=int)
        if name == "accept":
            p.add_argument("--digest", required=True)
    sub.add_parser("work", help="Claim at most one read-only job")
    return root


async def execute(c, args):
    match args.command:
        case "register":
            binding = Binding.model_validate_json(args.file.read_bytes())
            return {"binding": await c.register(binding)}
        case "revoke":
            await c.revoke(args.binding)
            return {"revoked": args.binding}
        case "create":
            return await c.detail(await c.create(args.binding, args.intent, args.key))
        case "work":
            mid = await c.run_once()
            return await c.detail(mid) if mid else {"processed": False}
        case "accept" | "cancel":
            await c.decide(
                args.mission, args.version, args.command, getattr(args, "digest", None)
            )
            return await c.detail(args.mission)
        case "detail":
            return await c.detail(args.mission)
        case _:
            raise ValueError("Unknown action")


async def main(args):
    scope = Scope(
        *(
            UUID(os.environ["NEXUS_" + key])
            for key in ("TENANT", "WORKSPACE", "PROJECT", "ENVIRONMENT")
        )
    )
    actor = UUID(os.environ["NEXUS_ACTOR"])
    wf, hr = origin("WORKFLO_ORIGIN"), origin("HANDRAIL_ORIGIN")
    if wf == hr:
        raise ValueError("Distinct origins required")
    async with (
        asyncpg.create_pool(
            os.environ["NEXUS_DSN"], min_size=1, max_size=2, command_timeout=15
        ) as pool,
        httpx.AsyncClient(base_url=wf, trust_env=False) as workflo,
        httpx.AsyncClient(base_url=hr, trust_env=False) as handrail,
    ):
        allowed = await pool.fetchval("""SELECT current_user='nexus_runtime' AND NOT rolsuper AND NOT rolbypassrls
            FROM pg_roles WHERE rolname=current_user""")
        if not allowed:
            raise Conflict("Use the restricted Nexus runtime role")
        engines = (
            workflo,
            handrail,
            os.environ["WORKFLO_TOKEN"],
            os.environ["HANDRAIL_TOKEN"],
        )
        return await execute(Coordinator(pool, scope, actor, engines), args)


if __name__ == "__main__":
    arguments = parser().parse_args()
    try:
        print(json.dumps(asyncio.run(main(arguments)), default=str, indent=2))
    except (Conflict, Unavailable) as exc:
        raise SystemExit(str(exc)) from None
    except (ValueError, KeyError, OSError, asyncpg.PostgresError, httpx.InvalidURL):
        raise SystemExit(
            "Command failed. Check configuration, scope, database and engine availability."
        ) from None
