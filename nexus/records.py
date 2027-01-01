"""Read existing Handrail shadow previews. No dispatch, business authorization or target I/O."""

import asyncio
import json
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

import httpx
from fastapi import Header, Request
from pydantic import BaseModel, Field, ValidationError

from nexus.canonical import digest, encode, sign
from nexus.observe import Binding, Details, Unavailable, read


class RecordCommand(BaseModel, extra="forbid"):
    action: Literal["attach", "refresh", "agree", "disagree"]
    slot: int | None = Field(default=None, strict=True, ge=1, le=5)
    facts_digest: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")


def context(a, cfg):
    return digest(
        [
            *([a["stage_guard"].get("binding")] if "stage_guard" in a else []),
            *([a["stage_guard"]["window"]] if "window" in a.get("stage_guard", {}) else []),
            a["identity"],
            a["delivery_digest"],
            a["comparison"],
            a["incident"],
            a["candidate"],
            a["observation_digest"],
            a["policy_current"],
            [x.model_dump(mode="json") for x in getattr(cfg, "review_sources", [])],
        ]
    )


def summarize(cfg, facts, raw, now):
    if not raw:
        return None
    pin = context(facts, cfg)
    rows = json.loads(raw)
    for item in rows:
        item["event_digest"] = digest(item)
        if (
            facts.get("stage_guard", {}).get("state","matched") != "matched"
            or item["pin"] != pin
            or not facts["policy_current"]
            or item["status"] == "stale"
            or now >= datetime.fromisoformat(item["preview"]["change"]["expires_at"])
        ):
            item["status"] = "stale"
    counts = {
        s: sum(x["status"] == s for x in rows)
        for s in ("pending", "agree", "disagree", "stale")
    }
    return {
        "items": rows,
        "counts": counts,
        "expected": len(rows),
        "authority": "feedback_only",
        "writes": 0,
    }


async def inspect(engines, refs, source):
    data = await read(
        engines[1], f"/v1/change-proposals/{source.proposal}", engines[3], Details
    )
    p = data.proposal
    if (
        (p.id, p.tenant_id, p.environment_id)
        != (source.proposal, refs.tenant, refs.environment)
        or p.status != "PROPOSED"
        or p.reconciliation_required
        or not p.preview_digest
        or not p.change
        or p.change.customer_id != source.customer
        or not p.change.previewed_at <= datetime.now(UTC) < p.change.expires_at
    ):
        return None
    return p.model_dump(mode="json", exclude={"tenant_id", "environment_id"})


def install(
    api, prefix, cfg, identity, access, result, Problem, signer, authorized, engines
):
    from nexus.assessment import load
    from nexus.response import lock

    sources = getattr(cfg, "review_sources", [])
    scope = (cfg.scope.tenant, cfg.binding_id)
    path = prefix + "/missions/{mid}/records"

    @api.get(prefix + "/record-inbox")
    async def inbox(req: Request, g=identity):
        from nexus.assessment import load_many

        async with access(g, snapshot=True) as db:
            rows = await db.fetch(
                """SELECT m.id,m.intent,max(r.recorded_at) AS updated
                FROM nexus.missions m JOIN nexus.shadow_records r ON
                (m.tenant,m.binding,m.id)=(r.tenant,r.binding,r.mission)
                WHERE m.tenant=$1 AND m.binding=$2 AND m.state<>'cancelled'
                AND r.plan_revision=(SELECT max(revision) FROM nexus.plans WHERE tenant=m.tenant AND mission=m.id)
                GROUP BY m.id,m.intent ORDER BY updated DESC,m.id LIMIT 100""",
                *scope,
            )
            facts = await load_many(db, cfg, [r["id"] for r in rows])
            return result(
                req,
                [
                    {
                        "id": r["id"],
                        "intent": r["intent"],
                        "counts": facts[r["id"]]["record_set"]["counts"],
                    }
                    for r in rows
                ],
            )

    @api.get(path + "/export")
    async def export_records(req: Request, mid: UUID, g=identity):
        async with access(g, snapshot=True) as db:
            a = await load(db, cfg, mid, Problem)
            if not a["record_set"]:
                raise Problem(404, "SET_NOT_FOUND")
            rows = await db.fetch(
                """SELECT body FROM nexus.shadow_records WHERE tenant=$1 AND binding=$2 AND mission=$3 AND plan_revision=$4 ORDER BY slot,revision""",
                *scope,
                mid,
                a["identity"]["plan_revision"],
            )
            record = {
                "assessment": a,
                "history": [json.loads(r["body"]) for r in rows],
                "omitted": [
                    "target_identifiers",
                    "business_receipts",
                    "other_plan_revisions",
                ],
            }
            return result(
                req,
                sign(
                    {
                        "schema": "nexus.shadow-records.v1",
                        "key_id": cfg.signing_id,
                        "record": record,
                        "record_digest": digest(record),
                    },
                    signer,
                ),
            )

    @api.post(path)
    async def command(
        req: Request,
        mid: UUID,
        body: RecordCommand,
        key: Annotated[UUID, Header(alias="Idempotency-Key")],
        g=identity,
    ):
        action = body.action
        reviewing = action in ("agree", "disagree")
        fp = digest([str(mid), body.model_dump()])
        if not sources or len(engines) != 4:
            raise Problem(403, "NO_SHADOW_SOURCES")
        if (action == "attach") != (body.slot is None) or (body.slot or 1) > len(
            sources
        ):
            raise Problem(422, "INVALID_SLOT")
        slots = list(range(1, len(sources) + 1)) if action == "attach" else [body.slot]

        async def check(db):
            if datetime.now(UTC) >= g.expires or (reviewing and not authorized(g)):
                raise Problem(403, "FRESH_SESSION_REQUIRED")
            prior = await db.fetchrow(
                "SELECT fingerprint,body FROM nexus.shadow_records WHERE tenant=$1 AND binding=$2 AND actor=$3 AND request_key=$4",
                *scope,
                g.actor,
                key,
            )
            if prior:
                if prior["fingerprint"] != fp:
                    raise Problem(409, "KEY_REUSED")
                return None, json.loads(prior["body"])["result"]
            a = await load(db, cfg, mid, Problem)
            if a.get("stage_guard", {}).get("state","matched") != "matched":
                raise Problem(409, "FRESH_STAGE_REQUIRED")
            records = a["record_set"]
            if (
                not a["policy_current"]
                or a["state"] in ("cancelled", "needs_review")
                or "plan_expired" in a["blockers"]
                or a["facts_digest"] != body.facts_digest
                or bool(records) == (action == "attach")
            ):
                raise Problem(409, "RELOAD_MISSION")
            if records:
                if records["expected"] != len(sources):
                    raise Problem(409, "SOURCES_CHANGED")
                item = records["items"][body.slot - 1]
                if item["preview"]["id"] != str(sources[body.slot - 1].proposal):
                    raise Problem(409, "SOURCES_CHANGED")
                if reviewing and (
                    item["status"] != "pending" or item["proposer"] == str(g.actor)
                ):
                    raise Problem(409, "REVIEW_NOT_AVAILABLE")
                if action == "refresh" and item["status"] != "stale":
                    raise Problem(409, "CURRENT_PREVIEW")
            return a, None

        async with access(g, True, reviewing) as db:
            _, prior = await check(db)
            if prior:
                return result(req, prior)
            refs = Binding.model_validate_json(
                await db.fetchval(
                    "SELECT refs FROM nexus.bindings WHERE tenant=$1 AND id=$2", *scope
                )
            )
        try:
            snapshots = await asyncio.gather(
                *(inspect(engines, refs, sources[i - 1]) for i in slots)
            )
        except (
            httpx.HTTPError,
            TimeoutError,
            Unavailable,
            ValidationError,
            ValueError,
        ):
            raise Problem(503, "HANDRAIL_UNAVAILABLE") from None
        async with access(g, True, reviewing) as db:
            await db.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended($1,0))",
                "app:" + str(cfg.binding_id),
            )
            await lock(db, cfg)
            await db.fetchval(
                "SELECT id FROM nexus.missions WHERE tenant=$1 AND binding=$2 AND id=$3 FOR SHARE",
                *scope,
                mid,
            )
            a, prior = await check(db)
            if prior:
                return result(req, prior)
            now = datetime.now(UTC)
            for i, p in zip(slots, snapshots, strict=True):
                old = a["record_set"]["items"][i - 1] if a["record_set"] else None
                valid = p and now < datetime.fromisoformat(p["change"]["expires_at"])
                if reviewing:
                    status = action if valid and p == old["preview"] else "stale"
                    p = old["preview"]
                else:
                    if not valid:
                        raise Problem(409, "PREVIEW_UNAVAILABLE")
                    status = "pending"
                rev = old["revision"] + 1 if old else 1
                outcome = {"action": action, "status": status, "mission": str(mid)}
                entry = {
                    "slot": i,
                    "revision": rev,
                    "preview": p,
                    "status": status,
                    "pin": context(a, cfg),
                    "proposer": old["proposer"] if reviewing else str(g.actor),
                    "actor": str(g.actor),
                    "at": now.isoformat(),
                    "result": outcome,
                    "prior_digest": old["event_digest"] if old else None,
                    "facts_digest": body.facts_digest,
                }
                saved = await db.fetchval(
                    """INSERT INTO nexus.shadow_records
                  (tenant,binding,mission,plan_revision,slot,revision,proposal,actor,request_key,fingerprint,body)
                  VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11) ON CONFLICT DO NOTHING RETURNING true""",
                    *scope,
                    mid,
                    a["identity"]["plan_revision"],
                    i,
                    rev,
                    sources[i - 1].proposal,
                    g.actor,
                    key,
                    fp,
                    encode(entry),
                )
                if not saved:
                    raise Problem(409, "PROPOSAL_ALREADY_LINKED")
            return result(req, outcome)
