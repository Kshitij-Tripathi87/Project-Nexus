"""Loopback API or private queue worker. Start one process for each role."""

import argparse
import asyncio
import os
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from typing import Literal

import asyncpg
import httpx
import uvicorn
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from fastapi.staticfiles import StaticFiles
from pydantic import Field

from nexus.api import Config, Strict, build_api
from nexus.control import Conflict, Coordinator
from nexus.dispatch import permitted
from nexus.observe import origin


class Peer(Strict):
    engine: Literal["workflo", "handrail"]
    key_id: str = Field(min_length=1, max_length=80)
    public_hex: str = Field(pattern="^[0-9a-f]{64}$")


class Deployment(Config):
    peers: tuple[Peer, ...] = ()


def load():
    return Deployment.model_validate_json(Path(os.environ["NEXUS_CONFIG"]).read_bytes())


def worker(pool, cfg, engines, current):
    def allowed(doc, actor, mid, plan):
        try:
            active = current()
        except (OSError, ValueError, KeyError):
            return False
        return (
            active.enabled
            and active.binding_id == cfg.binding_id
            and active.scope == cfg.scope
            and active.policy == cfg.policy
            and active.worker_id == cfg.worker_id
            and active.dispatch_public_hex == cfg.dispatch_public_hex
            and permitted(active, doc, actor, mid, plan)
        )

    return Coordinator(
        pool,
        cfg.scope,
        cfg.worker_id,
        engines,
        bound=cfg.binding_id,
        policy=cfg.policy,
        allowed=allowed,
    )


@asynccontextmanager
async def connections():
    wf, hr = origin("WORKFLO_ORIGIN"), origin("HANDRAIL_ORIGIN")
    if wf == hr or os.environ["WORKFLO_TOKEN"] == os.environ["HANDRAIL_TOKEN"]:
        raise ValueError("Distinct engine identities required")
    async with (
        asyncpg.create_pool(
            os.environ["NEXUS_DSN"], min_size=1, max_size=8, command_timeout=20
        ) as pool,
        httpx.AsyncClient(base_url=wf, trust_env=False) as workflo,
        httpx.AsyncClient(base_url=hr, trust_env=False) as handrail,
    ):
        if not await pool.fetchval("""SELECT current_user='nexus_runtime' AND NOT rolsuper AND NOT rolbypassrls
             AND to_regclass('nexus.job_sessions') IS NOT NULL FROM pg_roles WHERE rolname=current_user"""):
            raise ValueError("Restricted migrated database required")
        yield (
            pool,
            (
                workflo,
                handrail,
                os.environ["WORKFLO_TOKEN"],
                os.environ["HANDRAIL_TOKEN"],
            ),
        )


def mount_console(app):
    directory = Path(__file__).resolve().parents[1] / "dist" / "console"
    if (directory / "index.html").is_file():
        app.mount(
            "/console", StaticFiles(directory=directory, html=True), name="console"
        )


async def run_managed(mode, port):
    from nexus.federation import Managed
    from nexus.identity import Authority, provision
    from nexus.managed import managed_api

    path = Path(os.environ["NEXUS_MANAGED_CONFIG"])
    cfg = Managed.model_validate_json(path.read_bytes())

    def current():
        try:
            return Managed.model_validate_json(path.read_bytes()) == cfg
        except (ValueError, OSError):
            return False

    async with AsyncExitStack() as stack:
        pool = await stack.enter_async_context(
            asyncpg.create_pool(
                os.environ["NEXUS_DSN"], min_size=1, max_size=8, command_timeout=20
            )
        )
        if not await pool.fetchval("""SELECT current_user='nexus_runtime' AND NOT rolsuper AND NOT rolbypassrls
            AND to_regclass('nexus.sessions') IS NOT NULL FROM pg_roles WHERE rolname=current_user"""):
            raise ValueError("Restricted migrated database required")
        if mode in ("integrations", "integrations-once"):
            from nexus.integrations import tick

            while current():
                for realm in cfg.realms:
                    for site in realm.sites:
                        await tick(pool, site, current)
                if mode == "integrations-once":
                    return
                await asyncio.sleep(5)
            raise ValueError("Restart after configuration change")
        clients = {}
        workers = []
        tokens = set()
        for realm in cfg.realms:
            if mode == "api" and not os.environ[realm.secret_env]:
                raise ValueError("Missing provider credential")
            if mode == "api":
                await provision(pool, realm)
            for site in realm.sites:
                prefix = site.engine_prefix
                wf, hr = (
                    origin(prefix + k) for k in ("_WORKFLO_ORIGIN", "_HANDRAIL_ORIGIN")
                )
                wk, hk = (
                    os.environ[prefix + k]
                    for k in ("_WORKFLO_TOKEN", "_HANDRAIL_TOKEN")
                )
                if wf == hr or wk == hk or {wk, hk} & tokens or not wk or not hk:
                    raise ValueError("Distinct engine identities required")
                tokens.update((wk, hk))
                engines = (
                    await stack.enter_async_context(
                        httpx.AsyncClient(base_url=wf, trust_env=False)
                    ),
                    await stack.enter_async_context(
                        httpx.AsyncClient(base_url=hr, trust_env=False)
                    ),
                    wk,
                    hk,
                )
                clients[prefix] = engines
                workers.append(
                    Coordinator(
                        pool,
                        site.scope,
                        site.worker_id,
                        engines,
                        bound=site.binding_id,
                        policy=site.policy,
                        authority=Authority(realm, site, current),
                    )
                )
        if mode == "api":
            signer = Ed25519PrivateKey.from_private_bytes(
                bytes.fromhex(os.environ["NEXUS_SIGNING_HEX"])
            )
            oidc = await stack.enter_async_context(httpx.AsyncClient(trust_env=False))
            app = managed_api(pool, cfg, clients, signer, oidc, current)
            await uvicorn.Server(
                uvicorn.Config(
                    app,
                    host="127.0.0.1",
                    port=port,
                    access_log=False,
                    proxy_headers=False,
                )
            ).serve()
            return
        while current():
            for job in workers:
                try:
                    await job.run_once()
                except Conflict:
                    pass
            if mode == "once":
                return
            await asyncio.sleep(1)
        raise ValueError("Restart after configuration change")


async def run(mode, port):
    if "NEXUS_MANAGED_CONFIG" in os.environ:
        if "NEXUS_CONFIG" in os.environ:
            raise ValueError("Select one identity mode")
        return await run_managed(mode, port)
    if mode.startswith("integrations"):
        raise ValueError("Managed configuration required")
    async with connections() as (pool, engines):
        from nexus.identity import require_legacy

        cfg = load()
        await require_legacy(pool, cfg.scope)
        if mode == "api":
            signer = Ed25519PrivateKey.from_private_bytes(
                bytes.fromhex(os.environ["NEXUS_SIGNING_HEX"])
            )
            keys = {
                (p.engine, p.key_id): Ed25519PublicKey.from_public_bytes(
                    bytes.fromhex(p.public_hex)
                )
                for p in cfg.peers
            }
            if len(keys) != len(cfg.peers):
                raise ValueError("Duplicate event key")
            app = build_api(pool, cfg, engines, signer, keys, current=load)
            mount_console(app)
            await uvicorn.Server(
                uvicorn.Config(
                    app,
                    host="127.0.0.1",
                    port=port,
                    access_log=False,
                    proxy_headers=False,
                )
            ).serve()
            return
        while True:
            cfg = load()
            await require_legacy(pool, cfg.scope)
            if cfg.enabled:
                try:
                    await worker(pool, cfg, engines, load).run_once()
                except Conflict:
                    # Cancellation or a concurrent claim won. Do not replay a command.
                    pass
            if mode == "once":
                return
            await asyncio.sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=["api", "worker", "once", "integrations", "integrations-once"]
    )
    parser.add_argument("--port", type=int, default=8090)
    args = parser.parse_args()
    try:
        asyncio.run(run(args.mode, args.port))
    except (OSError, ValueError, KeyError, asyncpg.PostgresError, httpx.InvalidURL):
        raise SystemExit(
            "Check Nexus configuration, schema and service availability."
        ) from None
