"""Shadow incident journal. All mutations serialize inside a binding transaction."""

import json
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from pydantic import Field

from nexus.canonical import digest, encode, sign
from nexus.delivery import Closed
from nexus.identity import ADMINS, session

RULES = UUID(int=0)
BASE = " FROM nexus.response_events WHERE tenant=$1 AND binding=$2 "
LATEST = (
    "SELECT DISTINCT ON(stream) * "
    + BASE
    + " AND subject<>'rules' ORDER BY stream,version DESC"
)
CRITICAL = {
    "revision_changed",
    "artifact_mismatch",
    "deployment_identity_changed",
    "deployment_failure",
    "deployment_error",
    "health_unconfirmed",
    "source_configuration_changed",
}


class Rules(Closed):
    version: int = Field(ge=0, strict=True)
    critical_minutes: int = Field(ge=1, le=60, strict=True)
    warning_minutes: int = Field(ge=1, le=240, strict=True)
    provider_critical: bool = Field(strict=True)


class Command(Closed):
    version: int = Field(ge=1, strict=True)
    action: Literal["assign", "acknowledge", "escalate", "resolve"]
    assignee: UUID | None = None


def scope(site):
    return site.scope.tenant, site.binding_id


async def lock(db, site):
    await db.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended($1,0))",
        "incident:" + str(site.binding_id),
    )


async def policy(db, site):
    row = await db.fetchval(
        "SELECT body" + BASE + "AND stream=$3 ORDER BY version DESC LIMIT 1",
        *scope(site),
        RULES,
    )
    return (
        json.loads(row)
        if row
        else Rules(
            version=0, critical_minutes=15, warning_minutes=60, provider_critical=False
        ).model_dump()
    )


async def write(db, site, item, kind, actor=None, check=None):
    item["version"] += 1
    await db.execute(
        """INSERT INTO nexus.response_events(tenant,binding,stream,version,subject,kind,actor,check_id,body)
        VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9)""",
        *scope(site),
        UUID(item["id"]),
        item["version"],
        item["subject"],
        kind,
        actor,
        check,
        encode(item),
    )


async def collect(db, site, check, result, delivery):
    await lock(db, site)
    if await db.fetchval("SELECT true" + BASE + "AND check_id=$3", *scope(site), check):
        return
    subject = result.get("mission", "integration")
    row = await db.fetchval(
        "SELECT body"
        + BASE
        + "AND subject=$3 ORDER BY recorded_at DESC,version DESC LIMIT 1",
        *scope(site),
        subject,
    )
    item = json.loads(row) if row else None
    now = await db.fetchval("SELECT clock_timestamp()")
    drift = result["drift"]
    new = not item or item["resolved"]
    if new:
        if not drift:
            return
        item = {
            "id": str(uuid4()),
            "subject": subject,
            "version": 0,
            "rule": await policy(db, site),
            "opened": now.isoformat(),
            "count": 0,
            "assignee": None,
            "acknowledged": False,
            "escalated": False,
            "resolved": False,
            "severity": "warning",
            "reason": drift[0],
        }
    rule = item["rule"]
    critical = bool(CRITICAL.intersection(drift)) or (
        rule["provider_critical"] and "provider_unconfirmed" in drift
    )
    if new or (critical and item["severity"] != "critical"):
        if critical:
            item["severity"] = "critical"
            item["reason"] = next((x for x in drift if x in CRITICAL), drift[0])
            item["acknowledged"] = False
        due = now + timedelta(minutes=rule[item["severity"] + "_minutes"])
        item["due"] = min(item.get("due", due.isoformat()), due.isoformat())
    if drift:
        item["count"] += 1
        if item.get("clear"):
            item["acknowledged"] = False
    item.update(
        clear=not drift, check=str(check), checked=now.isoformat(), findings=drift
    )
    evidence = {
        "check": str(check),
        "observation": result,
        "scope": jsonable_encoder(site.scope),
        "binding": str(site.binding_id),
        "collected": item["checked"],
    }
    if delivery:
        observed = await db.fetchval(
            "SELECT result FROM nexus.observations WHERE tenant=$1 AND mission=$2",
            site.scope.tenant,
            delivery["mission"],
        )
        if observed:
            engines = json.loads(observed)
            evidence["engines"] = {
                "digest": digest(engines),
                **{
                    k: engines.get(k, {}).get("status") for k in ("workflo", "handrail")
                },
            }
        evidence.update(
            plan_digest=delivery["plan_digest"],
            mission_version=delivery["mission_version"],
            delivery=json.loads(delivery["body"]),
        )
    item["evidence_digest"] = digest(evidence)
    await write(
        db,
        site,
        {**item, "evidence": evidence},
        "opened" if new else ("detected" if drift else "recovered"),
        check=check,
    )


async def escalate_due(db, site, at=None):
    await lock(db, site)
    rows = await db.fetch(
        "SELECT body FROM ("
        + LATEST
        + """) latest WHERE body->>'resolved'='false'
        AND body->>'acknowledged'='false' AND body->>'escalated'='false'
        AND (body->>'due')::timestamptz<=coalesce($3::timestamptz,clock_timestamp()) LIMIT 100""",
        *scope(site),
        at,
    )
    for row in rows:
        item = json.loads(row["body"])
        item.pop("evidence", None)
        item["escalated"] = True
        await write(db, site, item, "deadline_escalated")


async def roster(db, site):
    rows = await db.fetch(
        """SELECT u.id,u.subject FROM nexus.users u JOIN nexus.memberships m ON u.tenant=m.tenant AND u.id=m.member
        WHERE m.tenant=$1 AND m.environment=$2 AND m.role='engineer' AND m.active AND u.active
        AND (m.required_group IS NULL OR EXISTS(SELECT 1 FROM nexus.directory_links l JOIN nexus.directory_groups g
        ON l.tenant=g.tenant AND l.group_id=g.id WHERE l.tenant=m.tenant AND l.member=u.id AND g.active AND g.id=m.required_group))
        ORDER BY u.subject FOR SHARE OF m,u""",
        site.scope.tenant,
        site.scope.environment,
    )
    return {str(x["id"]): x["subject"] for x in rows}


def install(api, prefix, site, identity, access, result, Problem, managed, signer):
    async def admin(db, g):
        if not managed:
            return False
        user = await session(db, managed.realm, g.session_slot, True)
        return bool(user and user["role"] in ADMINS and user["fresh"] and site.enabled)

    @api.get(prefix + "/incident-summary")
    async def summary(req: Request, g=identity):
        async with access(g) as db:
            pending = await db.fetchval(
                "SELECT count(*) FROM ("
                + LATEST
                + ") t WHERE body->>'resolved'='false' AND body->>'acknowledged'='false'",
                *scope(site),
            )
            return result(req, {"unacknowledged": pending})

    @api.get(prefix + "/incidents")
    async def inbox(req: Request, g=identity):
        async with access(g) as db:
            rows = await db.fetch(
                "SELECT body-'evidence' AS item FROM ("
                + LATEST
                + ") t ORDER BY (body->>'resolved')::boolean,recorded_at DESC LIMIT 200",
                *scope(site),
            )
            return result(
                req,
                {
                    "items": [json.loads(r["item"]) for r in rows],
                    "rules": await policy(db, site),
                    "can_edit": await admin(db, g),
                    "engineers": await roster(db, site)
                    if managed and g.role == "engineer"
                    else {},
                },
            )

    @api.post(prefix + "/incident-rules")
    async def configure(req: Request, body: Rules, g=identity):
        async with access(g) as db:
            if not await admin(db, g):
                raise Problem(403, "FRESH_ADMIN_REQUIRED")
            await lock(db, site)
            if body.version != (await policy(db, site))["version"]:
                raise Problem(409, "RULE_CHANGED")
            if body.critical_minutes > body.warning_minutes:
                raise Problem(422, "CRITICAL_DEADLINE_TOO_LONG")
            data = {**body.model_dump(), "version": body.version + 1}
            await db.execute(
                """INSERT INTO nexus.response_events(tenant,binding,stream,version,subject,kind,actor,body)
              VALUES($1,$2,$3,$4,'rules','rule_updated',$5,$6)""",
                *scope(site),
                RULES,
                data["version"],
                g.actor,
                encode(data),
            )
            return result(req, data)

    @api.post(prefix + "/incidents/{iid}")
    async def change(req: Request, iid: UUID, body: Command, g=identity):
        async with access(g, True) as db:
            if not managed:
                raise Problem(403, "MANAGED_REQUIRED")
            await lock(db, site)
            raw = await db.fetchval(
                "SELECT body"
                + BASE
                + "AND stream=$3 AND subject<>'rules' ORDER BY version DESC LIMIT 1",
                *scope(site),
                iid,
            )
            if not raw:
                raise Problem(404, "INCIDENT_NOT_FOUND")
            item = json.loads(raw)
            item.pop("evidence", None)
            if item["version"] != body.version or item["resolved"]:
                raise Problem(409, "INCIDENT_CHANGED")
            action = body.action
            if action == "assign":
                key = str(body.assignee)
                if key not in await roster(db, site):
                    raise Problem(422, "INVALID_ASSIGNEE")
                if key == item["assignee"]:
                    raise Problem(409, "ALREADY_ASSIGNED")
                item.update(assignee=key, acknowledged=False)
            elif action == "escalate":
                if item["escalated"]:
                    raise Problem(409, "ALREADY_ESCALATED")
                item["escalated"] = True
            elif item["assignee"] != str(g.actor):
                raise Problem(403, "ASSIGNEE_REQUIRED")
            elif action == "acknowledge":
                if item["acknowledged"]:
                    raise Problem(409, "ALREADY_ACKNOWLEDGED")
                item["acknowledged"] = True
            else:
                from nexus.integrations import pins

                if not item["clear"] or not item["acknowledged"] or not site.github_app:
                    raise Problem(409, "RECOVERY_REQUIRED")
                raw = await db.fetchval(
                    """SELECT body FROM nexus.integration_events WHERE tenant=$1 AND binding=$2 AND id=$3
                    AND recorded_at>clock_timestamp()-interval '5 minutes'""",
                    *scope(site),
                    UUID(item["check"]),
                )
                obs = json.loads(raw) if raw else {}
                if obs.get("config") != pins(site):
                    raise Problem(409, "REFRESH_REQUIRED")
                if "mission" in obs:
                    row = await db.fetchrow(
                        """SELECT d.id,d.body FROM nexus.delivery d JOIN nexus.missions m
                        ON (d.tenant,d.binding,d.mission,d.mission_version)=(m.tenant,m.binding,m.id,m.version)
                        WHERE d.tenant=$1 AND d.binding=$2 AND d.mission=$3 AND m.state<>'cancelled'
                        ORDER BY d.observed_at DESC,d.id LIMIT 1 FOR SHARE OF m""",
                        *scope(site),
                        UUID(obs["mission"]),
                    )
                    if (
                        not row
                        or str(row["id"]) != obs["delivery"]
                        or datetime.now(UTC).timestamp()
                        - json.loads(row["body"])["runtime"]["timestamp"]
                        > 300
                    ):
                        raise Problem(409, "REFRESH_REQUIRED")
                item["resolved"] = True
            await write(db, site, item, action, g.actor)
            return result(req, item)

    @api.get(prefix + "/incidents/{iid}/evidence")
    async def evidence(req: Request, iid: UUID, g=identity):
        async with access(g) as db:
            rows = await db.fetch(
                "SELECT version,kind,actor,recorded_at,body"
                + BASE
                + "AND stream=$3 AND subject<>'rules' ORDER BY version DESC LIMIT 100",
                *scope(site),
                iid,
            )
            if not rows:
                raise Problem(404, "INCIDENT_NOT_FOUND")
            events = []
            for r in rows:
                body = json.loads(r["body"])
                if (
                    "evidence" in body
                    and digest(body["evidence"]) != body["evidence_digest"]
                ):
                    raise Problem(409, "EVIDENCE_MISMATCH")
                events.append({**dict(r), "body": body})
            record = jsonable_encoder(
                {
                    "tenant": site.scope.tenant,
                    "binding": site.binding_id,
                    "incident": iid,
                    "authority": "shadow_only",
                    "events": events,
                    "truncated": rows[-1]["version"] > 1,
                }
            )
            return result(
                req,
                sign(
                    {
                        "schema": "nexus.incident.v1",
                        "record": record,
                        "record_digest": digest(record),
                        "key_id": site.signing_id,
                        "issued_at": datetime.now(UTC).isoformat(),
                    },
                    signer,
                ),
            )
