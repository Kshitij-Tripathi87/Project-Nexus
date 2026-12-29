"""Opt-in loopback fixture routes. Each command holds a transaction-scoped mission lock."""

import json
from typing import Literal
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from fastapi import Header, Request
from fastapi.encoders import jsonable_encoder
from pydantic import Field

from nexus.api import Grant, Problem, Strict, authorized, now
from nexus.canonical import digest, encode, sign
from nexus.control import Conflict
from nexus.fixture import apply_one, check, fixture, readback


class Incident(Strict):
    scenario: Literal["normal", "stale", "lost_ack"]


class Decision(Strict):
    version: int = Field(strict=True, ge=1)
    action: Literal[
        "accept", "check", "approve", "reject", "apply", "reconcile", "cancel"
    ]
    binding: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")


def require(ok):
    if not ok:
        raise Conflict("Invalid fixture dependency")


def verify(doc, key):
    body = dict(doc)
    try:
        key.verify(bytes.fromhex(body.pop("signature")), encode(body).encode())
    except (InvalidSignature, ValueError, KeyError, TypeError) as exc:
        raise Conflict("Invalid fixture signature") from exc
    return body


def view(m):
    events = [{**e, "detail": json.loads(e["detail"])} for e in m["events"]]
    require(len(events) == m["version"] and digest(m["plan"]) == m["digest"])
    data = {
        "mission": m["id"],
        "version": m["version"],
        "state": m["state"],
        "intent": m["intent"],
        "plan": m["plan"],
        "digest": m["digest"],
        "expires": m["expires"],
        "events": events,
        "rows": [],
        "report": None,
    }
    for e in events:
        d = e["detail"]
        if e["kind"] == "fixture_checked":
            data["report"] = d["report"]
            data["rows"] = [
                {
                    "preview": p,
                    "digest": digest(p),
                    "approval": None,
                    "effect": "pending",
                }
                for p in d["previews"]
            ]
        elif "customer" in d:
            row = next(
                r for r in data["rows"] if r["preview"]["customer"] == d["customer"]
            )
            require(row["digest"] == d["digest"])
            if e["kind"] == "row_approved":
                row["approval"] = str(e["actor"])
            else:
                row.update(effect=e["kind"], result=d)
    return jsonable_encoder(data)


async def execute(c, db, m, decision, cfg, signer):
    mid = m["id"]
    data = view(m)
    plan = m["plan"]["fixture"]
    scenario = plan["scenario"]
    op = decision.action
    target = decision.binding
    require(
        m["version"] == decision.version and m["state"] in ("awaiting_plan", "queued")
    )
    require(m["plan"]["profile"] == "signup.fixture.v1")
    rows = data["rows"]
    current = next((r for r in rows if r["effect"] != "readback_verified"), None)
    pending = current and current["effect"] == "unknown_effect"
    if op == "cancel":
        require(
            not pending
            and target == m["digest"]
            and not any(r["result"] for r in rows if "result" in r)
        )
        await c.decide(mid, m["version"], "cancel", reason="Operator cancelled fixture")
        return
    require(plan == fixture(scenario) and not m["revoked"])
    if op == "accept":
        require(m["state"] == "awaiting_plan")
        await c.decide(mid, 1, "accept", target, "Accepted exact synthetic scope")
        return
    require(
        m["state"] == "queued"
        and data["events"][1]["kind"] == "plan_accepted"
        and data["events"][1]["detail"]["digest"] == m["digest"]
    )
    require(
        await db.fetchval(
            """UPDATE nexus.outbox SET attempts=attempts+1,worker=$2
        WHERE mission=$1 AND state='ready' AND revision=1 RETURNING true""",
            mid,
            cfg.worker_id,
        )
    )
    state = "queued"
    if op == "check":
        require(not data["report"] and target == m["digest"] and m["expires"] > now())
        report = check(m, signer)
        previews = []
        if report["qa"] == "pass":
            for customer in plan["customers"]:
                row = await db.fetchrow(
                    "INSERT INTO nexus.demo_customers VALUES($1,$2,$3,'standard',1) RETURNING tier,revision",
                    cfg.scope.tenant,
                    mid,
                    customer,
                )
                previews.append(
                    {
                        "customer": customer,
                        "before": row["tier"],
                        "revision": row["revision"],
                        "after": plan["after"],
                        "action": plan["action"],
                        "policy": plan["policy"],
                        "proposer": str(cfg.worker_id),
                        "plan": target,
                        "expires": data["expires"],
                        "report": digest(report),
                        "max_rows": 1,
                    }
                )
        else:
            state = "needs_review"
        kind = "fixture_checked"
        detail = {"report": report, "previews": previews}
    else:
        require(
            current
            and len(rows) == 5
            and [r["preview"]["customer"] for r in rows] == plan["customers"]
        )
        report = verify(data["report"], signer.public_key())
        require(
            report["mission"] == str(mid)
            and report["plan"] == m["digest"]
            and report["qa"] == "pass"
        )
        row = next((r for r in rows if r["digest"] == target), None)
        require(row)
        p = row["preview"]
        customer = p["customer"]
        require(p["plan"] == m["digest"] and p["report"] == digest(data["report"]))
        detail = {"customer": customer, "digest": target}
        if op in ("approve", "reject"):
            require(
                not row["approval"]
                and str(c.actor) != p["proposer"]
                and m["expires"] > now()
            )
            kind = "row_approved" if op == "approve" else "row_rejected"
            if op == "reject":
                state = "needs_review"
        else:
            require(
                row == current
                and all(
                    r["approval"] and r["approval"] != r["preview"]["proposer"]
                    for r in rows
                )
            )
            require(op == ("reconcile" if pending else "apply"))
            if not pending:
                require(m["expires"] > now())
                applied = await apply_one(
                    db,
                    cfg.scope.tenant,
                    mid,
                    p,
                    scenario == "stale" and customer == "C",
                )
            if not pending and not applied:
                kind, state = "row_stale", "needs_review"
            elif not pending and scenario == "lost_ack" and customer == "C":
                kind = "unknown_effect"
            else:
                proof = await readback(db, mid, p)
                if proof:
                    kind = "readback_verified"
                    detail.update(
                        receipt=str(proof["receipt"]),
                        tier=proof["tier"],
                        revision=proof["revision"],
                        reconciled=bool(pending),
                    )
                    if customer == "E":
                        state = "demo_complete"
                        for earlier in rows[:-1]:
                            previous = await readback(db, mid, earlier["preview"])
                            if (
                                not previous
                                or str(previous["receipt"])
                                != earlier["result"]["receipt"]
                            ):
                                state = "needs_review"
                                detail["failed_final_readback"] = earlier["preview"][
                                    "customer"
                                ]
                                break
                else:
                    kind, state = "readback_failed", "needs_review"
    if state != "queued":
        await db.execute("UPDATE nexus.outbox SET state='done' WHERE mission=$1", mid)
    await c.advance(db, m, state, kind, detail)


def install(api, cfg, coordinator, identity, result, signer):
    prefix = "/nexus/v1/demo"
    key = Header(alias="Idempotency-Key", pattern=r"^[!-~]{8,96}$")

    @api.get(prefix)
    async def history(req: Request, g: Grant = identity):
        c = coordinator(g.actor)
        async with c.transaction() as db:
            await c.binding(db, cfg.binding_id)
            rows = await db.fetch(
                """SELECT id,intent,state,version,created_at FROM nexus.missions
                WHERE binding=$1 ORDER BY created_at DESC""",
                cfg.binding_id,
            )
            return result(req, [dict(r) for r in rows])

    @api.get(prefix + "/{mid}")
    async def detail(req: Request, mid: UUID, g: Grant = identity):
        m = await coordinator(g.actor).detail(mid)
        require(not m["revoked"] and m["plan"]["profile"] == "signup.fixture.v1")
        return result(req, sign(view(m), signer))

    async def command(g, body, k, mid=None):
        if not cfg.enabled or not authorized(g) or g.actor == cfg.worker_id:
            raise Problem(403, "REVIEW_REQUIRED")
        h = digest([str(cfg.binding_id), str(g.actor), k])
        fingerprint = digest([str(mid), body.model_dump()])
        async with coordinator(g.actor).transaction() as db:
            c = coordinator(g.actor, db)
            await db.execute("SELECT pg_advisory_xact_lock(hashtextextended($1,0))", h)
            saved = await db.fetchrow(
                "SELECT * FROM nexus.idempotency WHERE scope_hash=$1", h
            )
            if saved:
                require(saved["request_hash"] == fingerprint)
                return json.loads(saved["response"])
            if mid is None:
                mid = await c.create(
                    cfg.binding_id,
                    "BUG-101 · Signup support tier · " + body.scenario,
                    h,
                    "signup.fixture.v1",
                    fixture=fixture(body.scenario),
                )
            else:
                await db.fetchval(
                    "SELECT id FROM nexus.missions WHERE id=$1 FOR UPDATE", mid
                )
                m = await c.detail(mid)
                require(m["plan"]["profile"] == "signup.fixture.v1")
                if body.action in ("check", "apply", "reconcile"):
                    c = coordinator(cfg.worker_id, db)
                await execute(c, db, m, body, cfg, signer)
            response = {"mission": str(mid)}
            await db.execute(
                "INSERT INTO nexus.idempotency VALUES($1,$2,$3,$4,$5)",
                cfg.scope.tenant,
                h,
                fingerprint,
                mid,
                encode(response),
            )
            return response

    @api.post(prefix)
    async def create(req: Request, body: Incident, k: str = key, g: Grant = identity):
        return result(req, await command(g, body, k))

    @api.post(prefix + "/{mid}")
    async def decide(
        req: Request, mid: UUID, body: Decision, k: str = key, g: Grant = identity
    ):
        return result(req, await command(g, body, k, mid))
