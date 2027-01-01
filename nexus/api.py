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

from nexus.audit import export, investigations, shadow_review
from nexus.control import Conflict, Coordinator, Scope, digest, encode
from nexus.delivery import GitHubSource
from nexus.dispatch import issue, projection
from nexus.engines import ShadowPolicy, probe
from nexus.events import Envelope, InvalidEvent, feed, ingest
from nexus.history import Order, read_page
from nexus.observe import Binding, Unavailable, observe


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class LabReview(Strict):
    action: Literal["endorse", "revise", "reject"]
    receipt: str = Field(pattern=r"^[a-f0-9]{64}$")
    note: str = Field(min_length=4, max_length=400, pattern=r"^[^\x00-\x1f]+$")


class Grant(Strict):
    actor: UUID
    audience: Literal["nexus.v1"]
    role: Literal["reader", "engineer", "reviewer"]
    expires: AwareDatetime
    step_up_until: AwareDatetime | None = None


class Config(Strict):
    github: GitHubSource | None = None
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
    workflow_profile: Literal["observe.v1", "shadow.v1"] = "observe.v1"


Digest = Annotated[str, Field(pattern=r"^sha256:[a-f0-9]{64}$")]


class Investigation(Strict):
    repository: str = Field(
        pattern=r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99}$"
    )
    source_sha: str = Field(pattern=r"^[a-f0-9]{40}$")
    ci_run: str | None = Field(default=None, pattern=r"^[1-9][0-9]{0,19}$")
    ci_result: Literal["unknown", "passed", "failed"] = "unknown"
    artifact_digest: Digest | None = None
    deployment_id: str | None = Field(
        default=None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$"
    )
    runtime_digest: Digest | None = None
    health: Literal["unknown", "healthy", "unhealthy"] = "unknown"

    def report(self):
        if (
            self.artifact_digest
            and self.runtime_digest
            and self.artifact_digest != self.runtime_digest
        ):
            blocker = "artifact_mismatch"
        elif not self.ci_run or self.ci_result != "passed":
            blocker = "ci_failed" if self.ci_result == "failed" else "ci_unconfirmed"
        elif not self.artifact_digest:
            blocker = "build_digest_missing"
        elif not self.deployment_id:
            blocker = "deployment_identity_missing"
        elif not self.runtime_digest:
            blocker = "runtime_digest_missing"
        elif self.health != "healthy":
            blocker = "health_" + self.health
        else:
            blocker = "independent_proof_missing"
        return dict(
            self.model_dump(),
            provenance="human_attestation",
            assurance="blocked",
            blocker=blocker,
        )


class ShadowReview(Strict):
    decision: Literal["agree", "disagree"]
    preview_digest: str = Field(pattern="^[a-f0-9]{64}$")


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
    reports = investigations(m)
    return {
        "mission_id": str(m["id"]),
        "shadow_review": shadow_review(m),
        "owner_id": str(m["events"][0]["actor"]) if m["events"] else None,
        "investigation": reports[-1] if reports else None,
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


def build_api(
    pool,
    config,
    engines,
    signer,
    keys,
    current=None,
    *,
    synthetic=False,
    demo=False,
    execution=None,
    managed=None,
    proposal_store=None,
    repair_lab=None,
):
    if repair_lab is not None and (not synthetic or managed or config.policy or engines):
        raise ValueError("Repair lab requires detached synthetic mode")
    if proposal_store is not None and not synthetic:
        raise ValueError("Development proofs require a synthetic deployment")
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

    def principal(
        req: Request, credential: HTTPAuthorizationCredentials | None = bearer
    ):
        if managed:
            return req.state.grant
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

    from nexus.governance import install_governance

    access = install_governance(
        api,
        prefix,
        config,
        coordinator,
        identity,
        result,
        Problem,
        managed,
        signer,
        authorized,
        synthetic,
    )

    from nexus.records import install as install_records
    install_records(api,prefix,config,identity,access,result,Problem,signer,authorized,engines)

    @api.get(prefix + "/health/engines")
    async def health(req: Request, g: Grant = identity):
        wf, hr = await asyncio.gather(probe(engines[0], True), probe(engines[1], False))
        return result(req, {"workflo": wf, "handrail": hr})

    async def command(*args):
        data = await commit_command(*args)
        if data is None:
            raise Problem(409, "IDEMPOTENCY_CONFLICT")
        return data

    async def record_review(tx, db, g, mid, version, body):
        await db.fetchval("SELECT id FROM nexus.missions WHERE id=$1 FOR UPDATE", mid)
        from nexus.assessment import load as review_facts
        assessment = await review_facts(db, config, mid, Problem)
        if assessment.get("stage_guard", {}).get("state","matched") != "matched":
            raise Problem(409, "FRESH_STAGE_REQUIRED")
        m = await tx.detail(mid)
        if any(
            e["actor"] == g.actor
            for e in m["events"]
            if e["kind"] in ("plan_proposed", "mission_replanned")
        ):
            raise Problem(403, "INDEPENDENT_REVIEW_REQUIRED")
        if (
            m["version"] != version
            or m["state"] != "observed"
            or shadow_review(m)
            or m["plan"]["profile"] != "shadow.v1"
            or not config.policy
            or m["plan"]["policy_digest"] != digest(config.policy.model_dump())
        ):
            raise Conflict("Not reviewable")
        p = m["result"]["handrail"]
        if not p.get("change") or p["preview_digest"] != body.preview_digest:
            raise Conflict("Preview missing or changed")
        b = await tx.binding(db, config.binding_id)
        refs = Binding.model_validate_json(b["refs"]).model_copy(
            update={
                "mission": UUID(m["result"]["workflo"]["id"]),
                "proposal": UUID(p["id"]),
            }
        )
        fresh = (await observe(refs, *engines)).handrail
        latest = await review_facts(db, config, mid, Problem)
        if latest.get("stage_guard") != assessment.get("stage_guard"):
            raise Problem(409, "FRESH_STAGE_REQUIRED")
        if (
            fresh.model_dump(mode="json") != p
            or fresh.status != "PROPOSED"
            or fresh.reconciliation_required
            or not fresh.change
            or fresh.change.customer_id != config.policy.customer_id
            or not fresh.change.previewed_at <= now() < fresh.change.expires_at
            or not authorized(g)
            or (current and current() != config)
        ):
            raise Conflict("Stale preview or authorization")
        await tx.advance(
            db,
            m,
            "observed",
            "shadow_reviewed",
            {
                **body.model_dump(),
                "proposal_id": p["id"],
                "revision": p["revision"],
                "plan_digest": m["digest"],
                "observation_digest": digest(m["result"]),
            },
        )

    async def commit_command(g, op, key, body, mid=None, version=None):
        if g.role == "reader" or (
            op in ("accept", "shadow-review") and not authorized(g)
        ):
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
            if managed:
                from nexus.identity import mission_access

                slot = g.session_slot
                if (
                    not managed.current()
                    or await mission_access(db, managed.realm, config, slot, True)
                    != g.grant
                ):
                    raise Problem(401, "SESSION_REVOKED")
                if (op in ("accept", "shadow-review")) != (g.role == "reviewer"):
                    raise Problem(403, "ROLE_DENIED")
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

                if (
                    managed
                    and op == "accept"
                    and await db.fetchval(
                        """SELECT true FROM nexus.events WHERE mission=$1 AND actor=$2 AND
                       kind IN ('plan_proposed','mission_replanned')""",
                        mid,
                        g.actor,
                    )
                ):
                    raise Problem(403, "INDEPENDENT_REVIEW_REQUIRED")

                def issue_grant():
                    try:
                        grant_config = (
                            config.model_copy(update={"grants": {slot: g}})
                            if managed
                            else config
                        )
                        return issue(
                            grant_config, g, mid, body.plan_digest, signer, now()
                        )
                    except ValueError:
                        raise Problem(403, "DISPATCH_DENIED") from None

                if op == "shadow-review":
                    await record_review(tx, db, g, mid, version, body)
                else:
                    await tx.decide(
                        mid,
                        version,
                        op,
                        body.plan_digest if op == "accept" else None,
                        "Update human attestation"
                        if op == "investigation"
                        else (
                            body.acceptance_reason if op == "accept" else body.reason
                        ),
                        investigation=body.report() if op == "investigation" else None,
                        issue_grant=issue_grant,
                    )
            if managed and op == "accept":
                await db.execute(
                    "INSERT INTO nexus.job_sessions VALUES($1,$2,$3)",
                    s.tenant,
                    mid,
                    slot,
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

    @api.get(prefix + "/missions/intake")
    async def intake(req: Request, key: str = key_header, g: Grant = identity):
        """Recover a committed create without replaying it or disclosing its body."""
        c = coordinator(g.actor)
        hashed = digest(
            [str(config.binding_id), str(g.actor), "create", str(None), key]
        )
        async with c.transaction() as db:
            await c.binding(db, config.binding_id)
            mid = await db.fetchval(
                """SELECT m.id FROM nexus.idempotency i
              JOIN nexus.missions m ON m.tenant=i.tenant AND m.id=i.mission
              WHERE i.tenant=$1 AND m.binding=$2 AND i.scope_hash=$3""",
                s.tenant,
                config.binding_id,
                hashed,
            )
            return result(req, {"mission_id": mid} if mid else None)

    from nexus.assessment import load_many

    @api.get(prefix + "/missions")
    async def history(
        req: Request,
        cursor: str | None = Query(None, max_length=640),
        order: Order = "uuid",
        q: str = Query("", max_length=160, pattern=r"^[^\x00-\x1f]*$"),
        stage: str = Query("", max_length=48, pattern="^[a-z_]*$"),
        limit: int = Query(25, ge=1, le=100),
        g: Grant = identity,
    ):
        c = coordinator(g.actor)
        async with c.transaction(snapshot=True) as db:
            try:
                await c.binding(db, config.binding_id)
            except Conflict:
                raise Problem(403, "HISTORY_SCOPE_REVOKED") from None
            try:
                data, nxt, total = await read_page(
                    db, config, signer, order, cursor, limit, q.strip(), stage
                )
            except ValueError:
                raise Problem(422, "INVALID_CURSOR") from None
            except LookupError:
                raise Problem(404, "MISSION_NOT_FOUND") from None
            assessments = await load_many(
                db, config, [item["mission_id"] for item in data]
            )
            for item in data:
                a = assessments[item["mission_id"]]
                item["assessment"] = {
                    k: a[k]
                    for k in (
                        "schema",
                        "facts_digest",
                        "authority",
                        "comparison",
                        "relationship",
                        "blockers",
                        "next_action",
                        "required_role",
                        "execution_allowed",
                        "earliest_expiry",
                    )
                }
            response = result(req, data, nxt)
            response["meta"].update(total=total, order=order)
            return response

    async def load(mid, g):
        try:
            return await coordinator(g.actor).detail(mid)
        except Conflict:
            raise Problem(404, "MISSION_NOT_FOUND") from None

    if repair_lab is not None:
        if hasattr(repair_lab, "cancel_job"):
            @api.post(prefix + "/missions/{mid}/cancel-investigation")
            async def cancel_investigation(req: Request, mid: UUID, g: Grant = identity):
                if not authorized(g) or not config.enabled:
                    raise Problem(403, "REVIEWER_REQUIRED")
                if (await req.body()).strip() != b"{}" or req.query_params:
                    raise Problem(422, "NO_OVERRIDES")
                mission = await load(mid, g)
                if not repair_lab.cancel_job(config, mission):
                    raise Problem(409, "NOT_ACTIVE")
                return result(req, {"execution_allowed": False, "state":"cancelled"})

        if hasattr(repair_lab, "start_history"):
            @api.post(prefix + "/missions/{mid}/historical-repair")
            async def historical_repair(req: Request, mid: UUID, g: Grant = identity):
                if not authorized(g) or not config.enabled:
                    raise Problem(403, "REVIEWER_REQUIRED")
                if (await req.body()).strip() != b"{}" or req.query_params:
                    raise Problem(422, "NO_OVERRIDES")
                mission = await load(mid, g)
                if not mission["events"] or str(mission["events"][0]["actor"]) == str(g.actor):
                    raise Problem(403, "SEPARATE_REVIEWER_REQUIRED")
                if not repair_lab.start_history(config, mission, str(g.actor)):
                    raise Problem(409, "SCOPE_MISMATCH")
                return result(req, {"execution_allowed": False})

        if hasattr(repair_lab,"events"):
            from integration.p23.routes import install as install_streams
            install_streams(api,prefix,identity,repair_lab,load,config,result,principal,bearer,Problem)

        @api.post(prefix + "/missions/{mid}/repair-feedback")
        async def lab_feedback(req: Request, mid: UUID, body: LabReview, g: Grant = identity):
            if not authorized(g) or not config.enabled:
                raise Problem(403, "REVIEWER_REQUIRED")
            async with coordinator(g.actor).transaction() as db:
                mission = await coordinator(g.actor, db).detail(mid)
                if not mission["events"] or str(mission["events"][0]["actor"]) == str(g.actor):
                    raise Problem(403, "SEPARATE_REVIEWER_REQUIRED")
                decision = body.model_copy(update={"actor": str(g.actor)})
                state = await asyncio.to_thread(repair_lab.inspect, config, mission, decision)
                saved = (state or {}).get("decision")
                if not saved or any(saved[k] != v for k, v in {**body.model_dump(), "actor": str(g.actor)}.items()):
                    raise Problem(409, "STALE_OR_REVIEWED")
                return result(req, saved)

    @api.get(prefix + "/missions/{mid}")
    async def detail(req: Request, mid: UUID, g: Grant = identity):
        async with coordinator(g.actor).transaction(snapshot=True) as db:
            try:
                mission = await coordinator(g.actor, db).detail(mid, snapshot=True)
            except Conflict:
                raise Problem(404, "MISSION_NOT_FOUND") from None
            data = project(mission)
            assessment = (await load_many(db, config, [mid])).get(mid)
            if not assessment:
                raise Problem(404, "MISSION_NOT_FOUND")
            # Keep the detail payload stable on repeated reads. The envelope carries server_time.
            data["assessment"] = {
                k: v for k, v in assessment.items() if k != "evaluated_at"
            }
        if (
            authorized(g)
            and config.enabled
            and not mission["revoked"]
            and config.policy
            and mission["plan"].get("profile") == "shadow.v1"
            and mission["plan"]["policy_digest"] == digest(config.policy.model_dump())
            and mission["result"]
            and mission["result"]["handrail"].get("change")
        ):
            data["review_target"] = config.policy.customer_id
        if repair_lab is not None:
            lab = await asyncio.to_thread(repair_lab.inspect, config, mission)
            if lab is not None:
                data["repair_lab"] = lab
        if proposal_store is not None:
            proof = await asyncio.to_thread(proposal_store.project, config, mission)
            if proof is not None:
                if proof.get("job"):
                    from nexus.lineage import graph
                    proof["graph"] = graph(proof, data["assessment"])
                data["proposal_proof"] = proof
        return result(req, data)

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
        if managed and g.role == "reviewer":
            data["permissions"]["can_request_cancel"] = False
            if any(
                e["actor"] == g.actor
                and e["kind"] in ("plan_proposed", "mission_replanned")
                for e in m["events"]
            ):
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

    @api.post(prefix + "/missions/{mid}/shadow-review", status_code=202)
    async def review(
        req: Request,
        mid: UUID,
        body: ShadowReview,
        key: str = key_header,
        match: str = expected,
        g: Grant = identity,
    ):
        return result(
            req, await command(g, "shadow-review", key, body, mid, int(match[1:-1]))
        )

    @api.post(prefix + "/missions/{mid}/investigation", status_code=202)
    async def investigation(
        req: Request,
        mid: UUID,
        body: Investigation,
        key: str = key_header,
        match: str = expected,
        g: Grant = identity,
    ):
        return result(
            req, await command(g, "investigation", key, body, mid, int(match[1:-1]))
        )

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
