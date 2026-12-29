"""Nexus v1. A scoped deployment serves exactly one operator-provisioned binding."""

import asyncio
import json
from datetime import UTC, datetime
from hashlib import sha256
from itertools import pairwise
from typing import Annotated, Literal
from uuid import UUID, uuid4

import asyncpg
from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from nexus.audit import export
from nexus.control import Conflict, Coordinator, Scope, digest, encode
from nexus.dispatch import issue, projection
from nexus.engines import ShadowPolicy, probe
from nexus.events import Envelope, InvalidEvent, feed, ingest
from nexus.observe import Binding, Unavailable, observe


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class Grant(Strict):
    actor: UUID
    audience: Literal["nexus.v1"]
    role: Literal["reader", "engineer", "reviewer"]
    expires: AwareDatetime
    step_up_until: AwareDatetime | None = None


class Config(Strict):
    scope: Scope
    binding_id: UUID
    worker_id: UUID
    grants: dict[Annotated[str, Field(pattern="^[a-f0-9]{64}$")], Grant]
    signing_id: str = Field(min_length=1, max_length=80)
    dispatch_public_hex: str | None = Field(default=None, pattern="^[a-f0-9]{64}$")
    policy: ShadowPolicy | None = None
    enabled: bool = True


class Create(Strict):
    workspace_id: UUID
    project_id: UUID
    environment_id: UUID
    intent: str = Field(min_length=1, max_length=500, pattern=r"^[^\x00-\x1f]+$")
    workflow_profile: Literal["observe.v1", "shadow.v1"]


class Reason(Strict):
    reason: str = Field(min_length=1, max_length=300, pattern=r"^[^\x00-\x1f]+$")


class Accept(Strict):
    plan_version: int = Field(strict=True, ge=1)
    plan_digest: str = Field(pattern="^sha256:[0-9a-f]{64}$")
    acceptance_reason: str = Field(
        min_length=1, max_length=300, pattern=r"^[^\x00-\x1f]+$"
    )


class Problem(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code


def now():
    return datetime.now(UTC)


def authorized(g):
    return (
        g.role == "reviewer"
        and g.step_up_until
        and now() < min(g.step_up_until, g.expires)
    )


def project(m):
    return {
        "mission_id": str(m["id"]),
        "state": m["state"],
        "version": m["version"],
        "intent": m["intent"],
        "plan": m["plan"],
        "plan_digest": m["digest"],
        "expires_at": m["expires"].isoformat(),
        "aggregate_verdict": "unverified",
        "engines": m["result"],
        "attention_reasons": m["attention"],
        "workflow_url": f"/nexus/v1/missions/{m['id']}/workflow",
        "events_url": f"/nexus/v1/missions/{m['id']}/events",
    }


def workflow(m, grant):
    state = m["state"]
    dispatch = projection(m)
    nodes = []
    accepted = any(e["kind"] == "plan_accepted" for e in m["events"])
    for lane, step in zip(
        ("workflo", "handrail", "nexus"), m["plan"]["steps"], strict=True
    ):
        status = "unknown"
        if m["result"]:
            status = m["result"][lane]["status"] if lane != "nexus" else "observed"
        elif state == "awaiting_plan":
            status = "waiting_for_plan"
        nodes.append(
            {
                "node_id": step,
                "lane": lane,
                "owner": lane,
                "status": status,
                "label": step.replace("_", " "),
            }
        )
    return {
        "schema_version": "nexus.workflow-projection.v1",
        "mission_id": m["id"],
        "projection_version": m["version"],
        "source_event_sequence": m["version"],
        "as_of": now(),
        "partial": m["result"] is None,
        "nodes": nodes,
        "plan_accepted": accepted,
        "dispatch": dispatch,
        "edges": [
            {"from": a["node_id"], "to": b["node_id"], "kind": "depends_on"}
            for a, b in pairwise(nodes)
        ],
        "permissions": {
            "can_accept_plan": bool(authorized(grant))
            and (m["plan"].get("profile") != "shadow.v1" or dispatch is not None)
            and state == "awaiting_plan"
            and m["expires"] > now(),
            "can_request_cancel": grant.role != "reader"
            and state in ("awaiting_plan", "queued"),
        },
    }


def build_api(pool, config, engines, signer, keys, current=None, *, synthetic=False, demo=False, execution=None):
    api = FastAPI(title="Nexus mission API", version="1", docs_url=None, redoc_url=None)
    auth = HTTPBearer(auto_error=False)
    prefix = "/nexus/v1"
    s = config.scope
    if config.policy and (
        not config.dispatch_public_hex
        or signer.public_key().public_bytes_raw().hex() != config.dispatch_public_hex
    ):
        raise ValueError("Shadow dispatch requires a matching verification key")

    def coordinator(actor, db=None):
        return Coordinator(
            pool,
            s,
            actor,
            engines,
            db=db,
            policy=config.policy,
            bound=config.binding_id,
        )

    bearer = Depends(auth)

    def principal(credential: HTTPAuthorizationCredentials | None = bearer):
        grant = (
            config.grants.get(sha256(credential.credentials.encode()).hexdigest())
            if credential
            else None
        )
        if not grant or grant.expires <= now():
            raise Problem(401, "UNAUTHENTICATED")
        return grant

    identity = Depends(principal)

    def result(req, data, cursor=None):
        return {
            "data": data,
            "meta": {
                "api_version": "1",
                "request_id": req.state.rid,
                "server_time": now(),
                "next_cursor": cursor,
            },
        }

    def problem(req, status, code):
        return JSONResponse(
            {
                "error": {
                    "code": code,
                    "request_id": req.state.rid,
                    "retryable": status == 503,
                }
            },
            status_code=status,
            headers={"WWW-Authenticate": "Bearer"} if status == 401 else {},
        )

    @api.middleware("http")
    async def common(req, call_next):
        req.state.rid = str(uuid4())
        if current:
            try:
                if current() != config:
                    return problem(req, 503, "CONFIG_CHANGED")
            except (OSError, ValueError, KeyError):
                return problem(req, 503, "CONFIG_UNAVAILABLE")
        if req.method == "POST":
            if (
                req.headers.get("content-type", "").split(";")[0].strip()
                != "application/json"
            ):
                return problem(req, 415, "JSON_REQUIRED")
            size = 0
            chunks = []
            async for chunk in req.stream():
                size += len(chunk)
                if size > 16384:
                    return problem(req, 413, "BODY_TOO_LARGE")
                chunks.append(chunk)
            req._body = b"".join(chunks)
        try:
            response = await call_next(req)
        except (asyncpg.PostgresError, TimeoutError, OSError):
            return problem(req, 503, "STORAGE_UNAVAILABLE")
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Request-ID"] = req.state.rid
        return response

    @api.exception_handler(Problem)
    async def failure(req, err):
        return problem(req, err.status, err.code)

    @api.exception_handler(RequestValidationError)
    async def invalid(req, err):
        return problem(req, 422, "INVALID_REQUEST")

    @api.exception_handler(Conflict)
    async def conflict(req, err):
        if str(err) == "Unknown mission":
            return problem(req, 404, "MISSION_NOT_FOUND")
        return problem(req, 409, "STATE_CONFLICT")

    @api.exception_handler(InvalidEvent)
    async def bad_event(req, err):
        return problem(req, 403, "EVENT_REJECTED")

    @api.exception_handler(Unavailable)
    async def unavailable(req, err):
        return problem(req, 503, "ENGINE_UNAVAILABLE")

    @api.get(prefix + "/me")
    async def me(req: Request, g: Grant = identity):
        return result(
            req,
            {
                "actor": g.actor,
                "role": g.role,
                "scope": s,
                "enabled": config.enabled,
                "shadow_available": config.policy is not None,
                "synthetic": synthetic,
                **({"demo": True} if demo else {}),
            },
        )

    if demo:
        from nexus.demo import install
        linked = demo == "engine_shadow"
        if (
            not synthetic
            or linked != (execution is not None)
            or (linked and (not config.policy or len(engines) != 4))
            or (not linked and (engines or config.policy))
        ):
            raise ValueError("Fixtures require isolated demo configuration")
        install(api, config, coordinator, identity, result, signer, execution)
        return api

    @api.get(prefix + "/health/engines")
    async def health(req: Request, g: Grant = identity):
        wf, hr = await asyncio.gather(probe(engines[0], True), probe(engines[1], False))
        return result(req, {"workflo": wf, "handrail": hr})

    async def command(*args):
        data = await commit_command(*args)
        if data is None:
            raise Problem(409, "IDEMPOTENCY_CONFLICT")
        return data

    async def commit_command(g, op, key, body, mid=None, version=None):
        if g.role == "reader" or (op == "accept" and not authorized(g)):
            raise Problem(403, "FORBIDDEN")
        if not config.enabled and op != "cancel":
            raise Problem(403, "DISABLED")
        if op == "create" and (
            body.workspace_id,
            body.project_id,
            body.environment_id,
        ) != (s.workspace, s.project, s.environment):
            raise Problem(404, "SCOPE_NOT_FOUND")
        hashed = digest([str(config.binding_id), str(g.actor), op, str(mid), key])
        fingerprint = digest([version, body.model_dump(mode="json")])
        c = coordinator(g.actor)
        async with c.transaction() as db:
            await db.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended($1,0))", hashed
            )
            saved = await db.fetchrow(
                "SELECT * FROM nexus.idempotency WHERE scope_hash=$1", hashed
            )
            if saved:
                if saved["request_hash"] != fingerprint:
                    await db.execute(
                        """INSERT INTO nexus.attention(tenant,mission,reason)
                        VALUES($1,$2,'idempotency_conflict') ON CONFLICT DO NOTHING""",
                        s.tenant,
                        saved["mission"],
                    )
                    return None
                return json.loads(saved["response"])
            tx = coordinator(g.actor, db)
            if op == "create":
                b = await tx.binding(db, config.binding_id)
                if body.workflow_profile == "shadow.v1" and not config.policy:
                    raise Problem(409, "WORKFLOW_PROFILE_UNAVAILABLE")
                await observe(Binding.model_validate_json(b["refs"]), *engines)
                mid = await tx.create(
                    config.binding_id, body.intent, hashed, body.workflow_profile
                )
            else:
                if not await db.fetchval(
                    "SELECT true FROM nexus.missions WHERE id=$1 AND binding=$2",
                    mid,
                    config.binding_id,
                ):
                    raise Problem(404, "MISSION_NOT_FOUND")
                if op == "accept" and body.plan_version != version:
                    raise Conflict("Incorrect revision")

                def issue_grant():
                    try:
                        return issue(config, g, mid, body.plan_digest, signer, now())
                    except ValueError:
                        raise Problem(403, "DISPATCH_DENIED") from None

                await tx.decide(
                    mid,
                    version,
                    op,
                    body.plan_digest if op == "accept" else None,
                    body.acceptance_reason if op == "accept" else body.reason,
                    issue_grant=issue_grant,
                )
            data = project(await tx.detail(mid))
            await db.execute(
                "INSERT INTO nexus.idempotency VALUES($1,$2,$3,$4,$5)",
                s.tenant,
                hashed,
                fingerprint,
                mid,
                encode(data),
            )
            return data

    key_header = Header(alias="Idempotency-Key", pattern=r"^[!-~]{8,96}$")
    expected = Header(alias="If-Match", pattern=r'^"[1-9][0-9]{0,17}"$')

    @api.post(prefix + "/missions", status_code=202)
    async def create(
        req: Request, body: Create, key: str = key_header, g: Grant = identity
    ):
        return result(req, await command(g, "create", key, body))

    @api.get(prefix + "/missions")
    async def history(
        req: Request,
        cursor: UUID | None = None,
        limit: int = Query(25, ge=1, le=100),
        g: Grant = identity,
    ):
        c = coordinator(g.actor)
        async with c.transaction() as db:
            await c.binding(db, config.binding_id, True)
            rows = await db.fetch(
                """SELECT id AS mission_id,intent,state,version,created_at,
                EXISTS(SELECT 1 FROM nexus.attention a WHERE a.mission=nexus.missions.id) AS attention
                FROM nexus.missions
                WHERE binding=$1 AND ($2::uuid IS NULL OR id>$2) ORDER BY id LIMIT $3""",
                config.binding_id,
                cursor,
                limit + 1,
            )
            return result(
                req,
                [dict(r) for r in rows[:limit]],
                rows[limit - 1]["mission_id"] if len(rows) > limit else None,
            )

    async def load(mid, g):
        try:
            return await coordinator(g.actor).detail(mid)
        except Conflict:
            raise Problem(404, "MISSION_NOT_FOUND") from None

    @api.get(prefix + "/missions/{mid}")
    async def detail(req: Request, mid: UUID, g: Grant = identity):
        return result(req, project(await load(mid, g)))

    @api.get(prefix + "/missions/{mid}/export")
    async def snapshot(req: Request, mid: UUID, g: Grant = identity):
        return result(
            req,
            await export(
                coordinator(g.actor), mid, config.signing_id, signer, synthetic
            ),
        )

    @api.get(prefix + "/missions/{mid}/workflow")
    async def canvas(req: Request, mid: UUID, g: Grant = identity):
        m = await load(mid, g)
        data = workflow(m, g)
        if not config.enabled or m["revoked"]:
            data["permissions"]["can_accept_plan"] = False
        return result(req, data)

    @api.get(prefix + "/missions/{mid}/events")
    async def events(
        req: Request,
        mid: UUID,
        cursor: int = Query(0, ge=0, le=2**63 - 1),
        limit: int = Query(50, ge=1, le=100),
        g: Grant = identity,
    ):
        rows, next_cursor = await feed(
            coordinator(g.actor),
            mid,
            cursor,
            limit,
            config.signing_id,
            signer,
            config.binding_id,
        )
        return result(req, rows, next_cursor)

    @api.post(prefix + "/missions/{mid}/plan/accept", status_code=202)
    async def accept(
        req: Request,
        mid: UUID,
        body: Accept,
        key: str = key_header,
        match: str = expected,
        g: Grant = identity,
    ):
        return result(req, await command(g, "accept", key, body, mid, int(match[1:-1])))

    @api.post(prefix + "/missions/{mid}/cancel", status_code=202)
    async def cancel(
        req: Request,
        mid: UUID,
        body: Reason,
        key: str = key_header,
        match: str = expected,
        g: Grant = identity,
    ):
        return result(req, await command(g, "cancel", key, body, mid, int(match[1:-1])))

    @api.post(prefix + "/missions/{mid}/replan", status_code=202)
    async def replan(
        req: Request,
        mid: UUID,
        body: Reason,
        key: str = key_header,
        match: str = expected,
        g: Grant = identity,
    ):
        return result(req, await command(g, "replan", key, body, mid, int(match[1:-1])))

    @api.post("/internal/v1/events")
    async def incoming(req: Request, body: Envelope):
        return result(
            req,
            await ingest(coordinator(config.worker_id), body, keys, config.binding_id),
        )

    return api
