"""Opt-in loopback fixture routes. Each command holds a transaction-scoped mission lock."""

import json
from typing import Literal
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from fastapi import Header, Request
from fastapi.encoders import jsonable_encoder
from pydantic import Field, ValidationError

from nexus.api import Grant, Problem, Strict, authorized, now
from nexus.canonical import digest, encode, sign
from nexus.control import Conflict
from nexus.dispatch import issue
from nexus.fixture import apply_one, check, fixture, readback
from nexus.observe import StoredObservation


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


async def linked_task(c, m, cfg):
    link = m["plan"]["fixture"].get("shadow")
    require(bool(link) == bool(cfg.policy))
    if not link:
        return None
    task = await c.detail(UUID(link["mission"]))
    require(
        task["binding"] == m["binding"] == cfg.binding_id
        and task["digest"] == digest(task["plan"]) == link["digest"]
        and task["plan"]["profile"] == "shadow.v1"
        and task["plan"]["policy_digest"] == digest(cfg.policy.model_dump())
    )
    return task


def shadow_evidence(task):
    require(
        task["state"] == "observed" and not task["attention"] and not task["revoked"]
    )
    try:
        observed = StoredObservation.model_validate(task["result"])
    except ValidationError as exc:
        raise Conflict("Malformed shadow result") from exc
    recorded = [
        json.loads(e["detail"])
        for e in task["events"]
        if e["kind"] == "observation_recorded"
    ]
    require(
        len(recorded) == 1
        and recorded[0].get("result_digest") == digest(task["result"])
    )
    wf, hr = observed.workflo, observed.handrail
    require(
        wf.status == "completed"
        and wf.evidence.digest
        and hr.status == "PROPOSED"
        and hr.mode == "shadow"
        and hr.preview_digest
        and not hr.reconciliation_required
    )
    return observed.model_dump(mode="json")


def proposed_plan(scenario, execution):
    plan = fixture(scenario)
    if execution:
        plan.update(execution.inputs())
    return plan


async def execute(c, db, m, decision, cfg, signer, reviewer, execution):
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
    task = await linked_task(c, m, cfg)
    if op == "cancel":
        require(
            not pending
            and target == m["digest"]
            and not any(r["result"] for r in rows if "result" in r)
        )
        if task and task["state"] in ("awaiting_plan", "queued"):
            await c.decide(
                task["id"], task["version"], "cancel", reason="Parent cancelled"
            )
        await c.decide(mid, m["version"], "cancel", reason="Operator cancelled fixture")
        return
    require(
        {k: v for k, v in plan.items() if k != "shadow"}
        == proposed_plan(scenario, execution)
        and not m["revoked"]
    )
    if op == "accept":
        require(m["state"] == "awaiting_plan")
        await c.decide(mid, 1, "accept", target, "Accepted exact synthetic scope")
        if task:
            await c.decide(
                task["id"],
                1,
                "accept",
                task["digest"],
                "Bound to " + str(mid),
                issue_grant=lambda: issue(
                    cfg, reviewer, task["id"], task["digest"], signer, now()
                ),
            )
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
        evidence = shadow_evidence(task) if task else None
        report = (
            await execution.regression(m, signer) if execution else check(m, signer)
        )
        previews = []
        if report["qa"] == "pass":
            native = await execution.call(m, reviewer, "prepare") if execution else None
            for i, customer in enumerate(plan["customers"]):
                row = (
                    native[i]
                    if execution
                    else await db.fetchrow(
                        "INSERT INTO nexus.demo_customers VALUES($1,$2,$3,'standard',1) RETURNING tier,revision",
                        cfg.scope.tenant,
                        mid,
                        customer,
                    )
                )
                previews.append(
                    {
                        "customer": customer,
                        **({"native": row} if execution else {}),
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
        if task:
            detail["shadow"] = evidence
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
            if execution:
                detail["handrail"] = await execution.call(m, reviewer, op, p)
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
            proof = None
            unknown = False
            if not pending:
                require(m["expires"] > now())
            if execution:
                try:
                    outcome = await execution.call(
                        m, reviewer, "readback" if pending else "apply", p
                    )
                    applied = outcome["status"] != "STALE"
                    unknown = outcome["status"] == "UNKNOWN_EFFECT"
                    detail["handrail"] = outcome
                    if outcome["status"] == "APPLIED":
                        proof = outcome
                except (Conflict, TimeoutError, OSError):
                    applied = True
                    unknown = True
            elif not pending:
                applied = await apply_one(
                    db,
                    cfg.scope.tenant,
                    mid,
                    p,
                    scenario == "stale" and customer == "C",
                )
                unknown = scenario == "lost_ack" and customer == "C"
            if not pending and not applied:
                kind, state = "row_stale", "needs_review"
            elif not pending and unknown:
                kind = "unknown_effect"
            else:
                if not execution:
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
                            if execution:
                                try:
                                    previous = await execution.call(
                                        m, reviewer, "readback", earlier["preview"]
                                    )
                                    if previous["status"] != "APPLIED":
                                        previous = None
                                except (Conflict, TimeoutError, OSError):
                                    previous = None
                            else:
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


def install(api, cfg, coordinator, identity, result, signer, execution):
    prefix = "/nexus/v1/demo"
    key = Header(alias="Idempotency-Key", pattern=r"^[!-~]{8,96}$")

    @api.get(prefix)
    async def history(req: Request, g: Grant = identity):
        c = coordinator(g.actor)
        async with c.transaction() as db:
            await c.binding(db, cfg.binding_id)
            rows = await db.fetch(
                """SELECT id,intent,state,version,created_at FROM nexus.missions
                WHERE binding=$1 AND EXISTS (SELECT 1 FROM nexus.plans p
                WHERE p.mission=nexus.missions.id AND p.body->>'profile'='signup.fixture.v1')
                ORDER BY created_at DESC""",
                cfg.binding_id,
            )
            return result(req, [dict(r) for r in rows])

    @api.get(prefix + "/{mid}")
    async def detail(req: Request, mid: UUID, g: Grant = identity):
        async with coordinator(g.actor).transaction() as db:
            c = coordinator(g.actor, db)
            m = await c.detail(mid)
            require(not m["revoked"] and m["plan"]["profile"] == "signup.fixture.v1")
            data = view(m)
            task = await linked_task(c, m, cfg)
            if task:
                data["shadow"] = {
                    "state": task["state"],
                    "result": task["result"],
                    "plan": task["plan"],
                    "events": jsonable_encoder(task["events"]),
                }
            return result(req, sign(data, signer))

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
                plan = proposed_plan(body.scenario, execution)
                if cfg.policy:
                    child = await c.create(
                        cfg.binding_id,
                        "BUG-101 staging inspection and shadow preview",
                        digest([h, "shadow"]),
                        "shadow.v1",
                    )
                    task = await c.detail(child)
                    plan["shadow"] = {"mission": str(child), "digest": task["digest"]}
                mid = await c.create(
                    cfg.binding_id,
                    "BUG-101 · Signup support tier · " + body.scenario,
                    h,
                    "signup.fixture.v1",
                    fixture=plan,
                )
            else:
                await db.fetchval(
                    "SELECT id FROM nexus.missions WHERE id=$1 FOR UPDATE", mid
                )
                m = await c.detail(mid)
                require(m["plan"]["profile"] == "signup.fixture.v1")
                if body.action in ("check", "apply", "reconcile"):
                    c = coordinator(cfg.worker_id, db)
                await execute(c, db, m, body, cfg, signer, g, execution)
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
