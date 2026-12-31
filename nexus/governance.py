"""P3 read-only observers. No engine client, runner, model or target credentials."""

import json
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from uuid import UUID, uuid4

from asyncpg import UniqueViolationError
from fastapi import Header, Request
from pydantic import BaseModel, ConfigDict, Field

from nexus.canonical import digest, encode

Read = Literal["mission.read", "workflo.read", "handrail.preview.read"]
Key = Annotated[UUID, Header(alias="Idempotency-Key")]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Definition(Input):
    name: str = Field(max_length=64, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9 ._-]*$")
    version: str = Field(max_length=24, pattern=r"^[0-9]+[.][0-9]+[.][0-9]+$")
    capabilities: list[Read] = Field(min_length=1, max_length=3)


class Registration(Definition):
    policy_id: UUID


class Transition(Input):
    expected_revision: int = Field(strict=True, ge=1)
    state: Literal["suspended", "active", "revoked"]


class Probe(Input):
    capability: str = Field(max_length=64, pattern=r"^[a-z][a-z0-9_.-]*$")


class GrantRequest(Probe):
    agent_id: UUID
    mission_id: UUID


class Observation(GrantRequest):
    grant_id: UUID | None = None


CATALOG = {
    "mission.read": ("Mission state", "Nexus", "missions.state"),
    "workflo.read": ("Workflo inspection", "Workflo", "observations.workflo.status"),
    "handrail.preview.read": (
        "Handrail preview",
        "Handrail",
        "observations.handrail.status",
    ),
}


def decision(policy, capability):
    if capability not in CATALOG:
        return "shadow_boundary"
    return "allowed" if capability in policy["capabilities"] else "outside_policy"


def view(row):
    return dict(
        json.loads(row["body"]),
        id=str(row["id"]),
        revision=row["revision"],
        actor=str(row["actor"]),
        recorded_at=row["recorded_at"].isoformat(),
        mode="shadow",
    )


def install_governance(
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
):
    scope = (config.scope.tenant, config.binding_id)
    base = "SELECT * FROM nexus.governance WHERE tenant=$1 AND binding=$2 "

    @asynccontextmanager
    async def access(g, writing=False, reviewing=False, *, snapshot=False):
        if writing and (
            not config.enabled or g.role != ("reviewer" if reviewing else "engineer")
        ):
            raise Problem(403, "GOVERNANCE_READ_ONLY")
        c = coordinator(g.actor)
        async with c.transaction(snapshot=snapshot) as db:
            if writing:
                await db.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended($1,0))",
                    "governance:" + str(scope[1]),
                )
            if managed:
                from nexus.identity import mission_access

                if (
                    not managed.current()
                    or await mission_access(
                        db, managed.realm, config, g.session_slot, True
                    )
                    != g.grant
                ):
                    raise Problem(401, "SESSION_REVOKED")
            await c.binding(db, scope[1])
            yield db

    async def latest(db, kind, uid):
        row = await db.fetchrow(
            base + "AND kind=$3 AND id=$4 ORDER BY revision DESC LIMIT 1",
            *scope,
            kind,
            uid,
        )
        if not row:
            raise Problem(404, "RECORD_NOT_FOUND")
        return view(row)

    def reads(kind):
        async def listing(req: Request, g=identity):
            async with access(g) as db:
                rows = await db.fetch(
                    "SELECT * FROM (SELECT DISTINCT ON(id) * FROM nexus.governance "
                    "WHERE tenant=$1 AND binding=$2 AND kind=$3 ORDER BY id,revision DESC) x "
                    "ORDER BY recorded_at DESC,id LIMIT 100",
                    *scope,
                    kind,
                )
                return result(req, [view(row) for row in rows])

        async def detail(req: Request, uid: UUID, g=identity):
            async with access(g) as db:
                item = await latest(db, kind, uid)
                history = await db.fetch(
                    base + "AND kind=$3 AND id=$4 ORDER BY revision DESC LIMIT 100",
                    *scope,
                    kind,
                    uid,
                )
                return result(req, dict(item, history=[view(r) for r in history]))

        api.get(prefix + "/" + kind, name="list_" + kind)(listing)
        api.get(prefix + "/" + kind + "/{uid}", name="get_" + kind)(detail)

    for kind in ("policies", "agents", "agent-runs"):
        reads(kind)

    @api.post(prefix + "/policies/{uid}/simulate")
    async def simulate(req: Request, uid: UUID, body: Probe, g=identity):
        async with access(g) as db:
            policy = await latest(db, "policies", uid)
            return result(
                req, {"decision": decision(policy, body.capability), "mode": "shadow"}
            )

    grant_sql = """SELECT *, issued_at + interval '5 minutes' AS expires_at,
          COALESCE(outcome, CASE WHEN issued_at + interval '5 minutes' <= clock_timestamp()
          THEN 'expired' ELSE 'issued' END) AS state FROM nexus.read_grants
          WHERE tenant=$1 AND binding=$2 """

    def public(row):
        return {
            **json.loads(row["body"]),
            **{
                k: row[k]
                for k in (
                    "id",
                    "actor",
                    "issued_at",
                    "expires_at",
                    "state",
                    "closed_at",
                    "run_id",
                )
            },
            "mode": "shadow",
        }

    async def grant_record(db, uid):
        row = await db.fetchrow(grant_sql + " AND id=$3", *scope, uid)
        if not row:
            raise Problem(404, "GRANT_NOT_FOUND")
        return public(row)

    @api.get(prefix + "/capabilities")
    async def capabilities(req: Request, g=identity):
        async with access(g):
            return result(
                req,
                [
                    {
                        "id": cap,
                        "name": label,
                        "source": source,
                        "field": field,
                        "version": 1,
                        "mode": "shadow",
                        "limit": 1,
                        "ttl_seconds": 300,
                    }
                    for cap, (label, source, field) in CATALOG.items()
                ],
            )

    @api.get(prefix + "/execution-grants")
    async def grants(req: Request, g=identity):
        async with access(g) as db:
            rows = await db.fetch(
                grant_sql + " ORDER BY issued_at DESC,id LIMIT 100", *scope
            )
            return result(req, [public(row) for row in rows])

    @api.get(prefix + "/execution-grants/{uid}")
    async def grant_detail(req: Request, uid: UUID, g=identity):
        async with access(g) as db:
            return result(req, await grant_record(db, uid))

    @api.post(prefix + "/execution-grants/{uid}/revoke")
    async def revoke(req: Request, uid: UUID, body: Input, g=identity):
        async with access(g, True) as db:
            entry = await grant_record(db, uid)
            if entry["actor"] != g.actor:
                raise Problem(403, "GRANT_OWNER_REQUIRED")
            if entry["state"] == "revoked":
                return result(req, entry)
            if not await db.fetchval(
                """UPDATE nexus.read_grants SET outcome='revoked',
                closed_at=clock_timestamp() WHERE tenant=$1 AND binding=$2 AND id=$3
                AND outcome IS NULL AND issued_at + interval '5 minutes'>clock_timestamp() RETURNING true""",
                *scope,
                uid,
            ):
                raise Problem(409, "GRANT_CLOSED")
            return result(req, await grant_record(db, uid))

    async def binding_for(db, body):
        mission = await db.fetchrow(
            "SELECT version FROM nexus.missions WHERE tenant=$1 AND binding=$2 AND id=$3 FOR SHARE",
            *scope,
            body.mission_id,
        )
        if not mission:
            raise Problem(404, "MISSION_NOT_FOUND")
        plan = await db.fetchval(
            "SELECT digest FROM nexus.plans WHERE tenant=$1 AND mission=$2 ORDER BY revision DESC LIMIT 1",
            scope[0],
            body.mission_id,
        )
        if not plan:
            raise Problem(409, "MISSING_PLAN")
        return {"mission_version": mission["version"], "plan_digest": plan}

    @api.post(prefix + "/execution-grants")
    async def issue(req: Request, body: GrantRequest, key: Key, g=identity):
        async with access(g, True) as db:
            fingerprint = digest(body.model_dump(mode="json"))
            prior = await db.fetchrow(
                grant_sql + " AND actor=$3 AND request_key=$4", *scope, g.actor, key
            )
            if prior:
                if prior["fingerprint"] != fingerprint:
                    raise Problem(409, "KEY_REUSED")
                return result(req, public(prior))
            snapshot = await permissions(db, body)
            if snapshot["decision"] != "allowed":
                raise Problem(403, "GRANT_DENIED")
            data = {**snapshot, **await binding_for(db, body), "capability_version": 1}
            for k in ("trace", "decision", "status"):
                data.pop(k)
            uid = uuid4()
            await db.execute(
                """INSERT INTO nexus.read_grants
               (tenant,binding,id,actor,request_key,fingerprint,body) VALUES($1,$2,$3,$4,$5,$6,$7)""",
                *scope,
                uid,
                g.actor,
                key,
                fingerprint,
                encode(data),
            )
            return result(req, await grant_record(db, uid))

    @api.get(prefix + "/agent-runs/{uid}/trace")
    async def trace(req: Request, uid: UUID, g=identity):
        async with access(g) as db:
            run = await latest(db, "agent-runs", uid)
            grant = None
            if run.get("consumed_grant"):
                grant = await grant_record(db, UUID(run["consumed_grant"]))
                if grant["run_id"] != uid:
                    raise Problem(409, "GRANT_LINK_INVALID")
            return result(
                req, {"run": run, "grant": grant, "record_digest": digest(run)}
            )

    async def permissions(db, body):
        agent = await latest(db, "agents", body.agent_id)
        policy = await latest(db, "policies", UUID(agent["policy_id"]))
        cap = body.capability
        reason = decision(policy, cap)
        if agent["state"] != "active":
            reason = agent["state"]
        elif reason == "allowed" and cap not in agent["capabilities"]:
            reason = "outside_registration"
        snapshot = dict(
            body.model_dump(mode="json"),
            name=agent["name"],
            version=agent["version"],
            policy_id=policy["id"],
            policy_name=policy["name"],
            policy_version=policy["version"],
            agent_revision=agent["revision"],
            decision=reason,
            status="denied",
            trace=[],
        )
        return snapshot

    async def observe(db, body, g, run_id):
        snapshot = await permissions(db, body)
        if snapshot["decision"] != "allowed":
            return snapshot
        if not body.grant_id:
            return dict(snapshot, decision="grant_required")
        grant = await grant_record(db, body.grant_id)
        if grant["actor"] != g.actor:
            raise Problem(403, "GRANT_OWNER_REQUIRED")
        if grant["state"] != "issued":
            return dict(snapshot, decision="grant_" + grant["state"])
        if (
            any(
                grant[k] != snapshot[k]
                for k in (
                    "mission_id",
                    "agent_id",
                    "capability",
                    "policy_id",
                    "agent_revision",
                )
            )
            or grant["capability_version"] != 1
        ):
            return dict(snapshot, decision="binding_mismatch")
        facts = await binding_for(db, body)
        if any(grant[k] != v for k, v in facts.items()):
            return dict(snapshot, decision="mission_changed")
        consumed = await db.fetchval(
            """UPDATE nexus.read_grants SET closed_at=clock_timestamp(),
            outcome='consumed',run_id=$4 WHERE tenant=$1 AND binding=$2 AND id=$3
            AND outcome IS NULL AND issued_at + interval '5 minutes'>clock_timestamp() RETURNING true""",
            *scope,
            body.grant_id,
            run_id,
        )
        if not consumed:
            return dict(snapshot, decision="grant_expired")
        cap = body.capability
        if cap == "mission.read":
            status = await db.fetchval(
                "SELECT state FROM nexus.missions WHERE tenant=$1 AND binding=$2 AND id=$3",
                *scope,
                body.mission_id,
            )
        else:
            status = await db.fetchval(
                "SELECT result -> $3::text ->> 'status' FROM nexus.observations "
                "WHERE tenant=$1 AND mission=$2",
                scope[0],
                body.mission_id,
                cap.split(".")[0],
            )
        return dict(
            snapshot,
            **facts,
            consumed_grant=str(body.grant_id),
            status="observed" if status else "unavailable",
            trace=[{"source": cap, "value": status}],
        )

    async def save(req, g, key, body, kind, uid=None):
        data = body.model_dump(mode="json")
        fingerprint = digest([str(g.actor), kind, str(uid), data])
        async with access(g, True) as db:
            prior = await db.fetchrow(base + "AND request_key=$3", *scope, key)
            if prior:
                if prior["fingerprint"] != fingerprint:
                    raise Problem(409, "KEY_REUSED")
                return result(req, view(prior))
            revision = 1
            if isinstance(body, Transition):
                old = await latest(db, kind, uid)
                if old["owner"] != str(g.actor):
                    raise Problem(403, "OWNER_REQUIRED")
                if (
                    old["revision"] != body.expected_revision
                    or old["state"] == "revoked"
                    or old["state"] == body.state
                ):
                    raise Problem(409, "INVALID_TRANSITION")
                revision += old["revision"]
                data = {
                    k: old[k]
                    for k in ("name", "version", "policy_id", "capabilities", "owner")
                }
                data["state"] = body.state
            elif isinstance(body, Observation):
                uid = uuid4()
                data = await observe(db, body, g, uid)
            else:
                if len(set(body.capabilities)) != len(body.capabilities):
                    raise Problem(422, "DUPLICATE_CAPABILITY")
                data.update(
                    owner=str(g.actor),
                    state="active" if kind == "agents" else "published",
                )
                if isinstance(body, Registration):
                    policy = await latest(db, "policies", body.policy_id)
                    if not set(body.capabilities).issubset(policy["capabilities"]):
                        raise Problem(403, "OUTSIDE_POLICY")
            try:
                row = await db.fetchrow(
                    """INSERT INTO nexus.governance
                    (tenant,binding,kind,id,revision,actor,request_key,fingerprint,body)
                    VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9) RETURNING *""",
                    *scope,
                    kind,
                    uid or uuid4(),
                    revision,
                    g.actor,
                    key,
                    fingerprint,
                    encode(data),
                )
            except UniqueViolationError:
                raise Problem(409, "VERSION_EXISTS") from None
            return result(req, view(row))

    @api.post(prefix + "/policies")
    async def publish_policy(req: Request, body: Definition, key: Key, g=identity):
        return await save(req, g, key, body, "policies")

    @api.post(prefix + "/agents")
    async def register_agent(req: Request, body: Registration, key: Key, g=identity):
        return await save(req, g, key, body, "agents")

    @api.post(prefix + "/agents/{uid}/state")
    async def transition_agent(
        req: Request, uid: UUID, body: Transition, key: Key, g=identity
    ):
        return await save(req, g, key, body, "agents", uid)

    @api.post(prefix + "/agent-runs")
    async def inspect_mission(req: Request, body: Observation, key: Key, g=identity):
        return await save(req, g, key, body, "agent-runs")

    from nexus.assurance import install

    install(
        api,
        prefix,
        config,
        identity,
        result,
        Problem,
        access,
        latest,
        grant_record,
        view,
        signer,
        authorized,
        synthetic,
    )

    from nexus.assessment import install as install_assessment

    install_assessment(
        api, prefix, config, identity, access, result, Problem, signer, authorized
    )
    from nexus.delivery import install_delivery
    from nexus.integrations import install as install_integrations
    from nexus.response import install as install_response

    install_response(
        api, prefix, config, identity, access, result, Problem, managed, signer
    )
    install_integrations(api, prefix, config, identity, access, result, Problem)

    install_delivery(
        api, prefix, config, identity, result, Problem, access, signer, synthetic
    )
    return access
