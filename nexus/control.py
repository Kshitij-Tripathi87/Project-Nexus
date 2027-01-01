"""Internal observation and shadow mission coordinator. All identities come from trusted server context."""

import json
from contextlib import asynccontextmanager
from dataclasses import dataclass
from uuid import UUID, uuid4

from nexus.canonical import digest, encode
from nexus.dispatch import TOOLS, expected_stage
from nexus.dispatch import profile as dispatch_profile
from nexus.engines import execute_shadow
from nexus.observe import Binding, Rejected, Unavailable, observe


class Conflict(Exception):
    """Invalid scope, stale revision or closed operation."""


@dataclass(frozen=True)
class Scope:
    tenant: UUID
    workspace: UUID
    project: UUID
    environment: UUID


MOVES = {
    "observed": {
        "code_verified": {"code_verified"},
    },
    "awaiting_plan": {
        "mission_replanned": {"awaiting_plan"},
        "plan_accepted": {"queued"},
        "cancelled": {"cancelled"},
    },
    "queued": {
        "fixture_checked": {"queued","needs_review"},
        "row_approved": {"queued"},
        "unknown_effect": {"queued"},
        "readback_verified": {"queued","demo_complete"},
        "row_stale": {"needs_review"},
        "readback_failed": {"needs_review"},
        "row_rejected": {"needs_review"},
        "cancelled": {"cancelled"},
        "cancel_pending_reconciliation": {"needs_review"},
        "dispatch_blocked": {"needs_review"},
        "observation_started": {"queued"},
        "workflo_requested": {"queued"},
        "handrail_requested": {"queued"},
        "readback_requested": {"queued"},
        "proposal_read_requested": {"queued"},
        "observation_unavailable": {"queued", "needs_review"},
        "dispatch_requires_reconciliation": {"needs_review"},
        "observation_recorded": {"observed"},
    },
}
FACTS = {
    "workflo.step.completed",
    "handrail.preview.ready",
    "handrail.reconciliation.required",
}


def require_transition(old, new, kind):
    # Nexus-only review fact. It can never move the saga or arrive from an engine.
    if kind == "shadow_reviewed" and old == new == "observed":
        return
    if kind in FACTS and old == new and old in {"queued", "observed", "needs_review", "code_verified"}:
        return
    if new not in MOVES.get(old, {}).get(kind, set()):
        raise Conflict("Illegal transition")


class Coordinator:
    def __init__(
        self,
        pool,
        scope: Scope,
        actor: UUID,
        engines,
        *,
        db=None,
        policy=None,
        allowed=None,
        bound=None,
        authority=None,
    ):
        self.authority = authority
        self.db, self.policy, self.allowed, self.bound = db, policy, allowed, bound
        self.pool, self.scope, self.actor = pool, scope, actor
        self.engines = (
            engines  # server-provisioned tuple of clients and identities for scope
        )

    @asynccontextmanager
    async def transaction(self, *, snapshot=False):
        if self.db is not None:
            yield self.db
            return
        isolation = "repeatable_read" if snapshot else None
        async with self.pool.acquire() as db, db.transaction(isolation=isolation):
            await db.execute(
                "SELECT set_config('nexus.tenant',$1,true)", str(self.scope.tenant)
            )
            yield db

    async def register(self, refs: Binding):
        """Internal provisioning. Confirm both native records before storing their mapping."""
        await observe(refs, *self.engines)
        s = self.scope
        body = refs.model_dump(mode="json")
        key = digest(
            [str(s.tenant), str(s.workspace), str(s.project), str(s.environment), body]
        )
        async with self.transaction() as db:
            await db.execute(
                """INSERT INTO nexus.bindings(tenant,id,workspace,project,environment,refs,digest)
                VALUES($1,$2,$3,$4,$5,$6,$7) ON CONFLICT(tenant,digest) DO NOTHING""",
                s.tenant,
                uuid4(),
                s.workspace,
                s.project,
                s.environment,
                encode(body),
                key,
            )
            row = await db.fetchrow("SELECT * FROM nexus.bindings WHERE digest=$1", key)
            if row["revoked_at"]:
                raise Conflict("Revoked mapping")
            return row["id"]

    async def binding(self, db, key, allow_revoked=False):
        s = self.scope
        b = await db.fetchrow(
            """SELECT * FROM nexus.bindings WHERE id=$1 AND workspace=$2
            AND project=$3 AND environment=$4 FOR SHARE""",
            key,
            s.workspace,
            s.project,
            s.environment,
        )
        if (
            (self.bound and self.bound != key)
            or not b
            or (b["revoked_at"] and not allow_revoked)
        ):
            raise Conflict("Inactive mapping")
        return b

    async def revoke(self, key):
        s = self.scope
        async with self.transaction() as db:
            result = await db.fetchval(
                """UPDATE nexus.bindings SET revoked_at=clock_timestamp()
                WHERE id=$1 AND workspace=$2 AND project=$3 AND environment=$4
                AND revoked_at IS NULL RETURNING id""",
                key,
                s.workspace,
                s.project,
                s.environment,
            )
            if not result:
                raise Conflict("Inactive mapping")

    async def event(self, db, mid, seq, kind, detail):
        await db.execute(
            """INSERT INTO nexus.events(tenant,mission,seq,actor,kind,detail)
            VALUES($1,$2,$3,$4,$5,$6)""",
            self.scope.tenant,
            mid,
            seq,
            self.actor,
            kind,
            encode(detail),
        )

    async def save_plan(self, db, mid, plan):
        await db.execute(
            "INSERT INTO nexus.plans VALUES($1,$2,$3,$4,$5,clock_timestamp()+interval '1 hour')",
            self.scope.tenant,
            mid,
            plan["revision"],
            digest(plan),
            encode(plan),
        )
        await db.executemany(
            "INSERT INTO nexus.mission_steps VALUES($1,$2,$3,$4,$5)",
            [
                (self.scope.tenant, mid, plan["revision"], step, i)
                for i, step in enumerate(plan["steps"], 1)
            ],
        )

    async def create(self, key, intent, request_key, profile="observe.v1", *, fixture=None):
        intent = intent.strip()
        async with self.transaction() as db:
            b = await self.binding(db, key)
            mid = uuid4()
            created = await db.fetchval(
                """INSERT INTO nexus.missions(tenant,id,binding,request_key,intent,version,state)
                VALUES($1,$2,$3,$4,$5,1,'awaiting_plan') ON CONFLICT(tenant,request_key) DO NOTHING RETURNING id""",
                self.scope.tenant,
                mid,
                key,
                request_key,
                intent,
            )
            if not created:
                previous = await db.fetchrow(
                    "SELECT * FROM nexus.missions WHERE request_key=$1", request_key
                )
                if previous["binding"] != key or previous["intent"] != intent:
                    raise Conflict("Idempotency conflict")
                return previous["id"]
            plan = {
                "binding_digest": b["digest"],
                "mission": str(mid),
                "intent": intent,
                "revision": 1,
                "steps": [
                    "read_workflo_inspection",
                    "read_handrail_shadow",
                    "record_observation",
                ],
            }
            plan["profile"] = profile
            if profile == "shadow.v1" and self.policy:
                plan["steps"] = [
                    "workflo_inspection",
                    "handrail_shadow",
                    "record_observation",
                ]
                plan["policy_digest"] = digest(self.policy.model_dump())
                plan["dispatch_profile"] = digest(dispatch_profile())
                plan["source_commit"] = self.policy.source_commit
                plan["action"] = "customer.set_support_tier"
                plan["environment"] = self.policy.environment
                plan["support_tier"] = self.policy.support_tier
            elif profile == "signup.fixture.v1" and fixture:
                plan.update(steps=fixture["steps"], fixture=fixture)
            elif profile != "observe.v1":
                raise Conflict("Workflow profile unavailable")
            await self.save_plan(db, mid, plan)
            await self.event(db, mid, 1, "plan_proposed", {"digest": digest(plan)})
            return mid

    async def detail(self, mid, *, snapshot=False):
        async with self.transaction() as db:
            m = await db.fetchrow(
                "SELECT * FROM nexus.missions WHERE id=$1" + ("" if snapshot else " FOR SHARE"), mid
            )
            if not m:
                raise Conflict("Unknown mission")
            binding = await self.binding(db, m["binding"], True)
            plan = await db.fetchrow(
                "SELECT * FROM nexus.plans WHERE mission=$1 ORDER BY revision DESC LIMIT 1",
                mid,
            )
            events = await db.fetch(
                "SELECT * FROM nexus.events WHERE mission=$1 ORDER BY seq", mid
            )
            result = await db.fetchval(
                "SELECT result FROM nexus.observations WHERE mission=$1", mid
            )
            attention = await db.fetch(
                "SELECT reason FROM nexus.attention WHERE mission=$1 ORDER BY raised_at",
                mid,
            )
            return {
                "attention": [r["reason"] for r in attention],
                "revoked": binding["revoked_at"] is not None,
                **dict(m),
                "plan": json.loads(plan["body"]),
                "digest": plan["digest"],
                "expires": plan["expires_at"],
                "events": [dict(e) for e in events],
                "result": json.loads(result) if result else None,
            }

    async def verify_isolation_receipt(self, mid, receipt_bytes, expect, now):
        """Verify a Workflo v5 isolation receipt and record the typed outcome.

        The verifier (nexus.isolation.inspect_receipt) is the single source of
        truth. The caller supplies operator-pinned Expectations from trusted
        configuration; never from the receipt payload. Returns the typed
        verification record. Raises Conflict on mission-level failure.
        """
        from nexus.isolation import inspect_receipt  # lazy: breaks import cycle
        try:
            evaluated = inspect_receipt(receipt_bytes, expect, now)
        except (ValueError, RecursionError, OverflowError) as exc:
            # Record rejected outcome with reason, then fail closed.
            async with self.transaction() as db:
                m = await db.fetchrow(
                    "SELECT * FROM nexus.missions WHERE id=$1 FOR UPDATE", mid
                )
                if not m:
                    raise Conflict("Unknown mission") from None
                reason = type(exc).__name__ + ": " + str(exc)
                await db.execute(
                    """INSERT INTO nexus.isolation_receipts
                    (tenant,mission,receipt_id,run_id,attempt_id,sandbox_id,
                     payload_digest,qa_claim,verifier_key_id,outcome,reason)
                    VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,'rejected',$10)
                    ON CONFLICT DO NOTHING""",
                    self.scope.tenant,
                    mid,
                    expect.receipt_id,
                    expect.run_id,
                    expect.attempt_id,
                    expect.sandbox_id,
                    "sha256:" + "0" * 64,
                    "inconclusive",
                    expect.key_id,
                    reason,
                )
            raise Conflict("Isolation receipt rejected") from None

        async with self.transaction() as db:
            m = await db.fetchrow(
                "SELECT * FROM nexus.missions WHERE id=$1 FOR UPDATE", mid
            )
            if not m:
                raise Conflict("Unknown mission")
            # Replay fence: a verified receipt_id may only ever advance one
            # mission. An already-recorded receipt for another mission blocks.
            other = await db.fetchval(
                """SELECT mission FROM nexus.isolation_receipts
                WHERE tenant=$1 AND receipt_id=$2 AND outcome='verified'
                AND mission<>$3 LIMIT 1""",
                self.scope.tenant,
                expect.receipt_id,
                mid,
            )
            if other:
                raise Conflict("Receipt already bound to another mission")
            await db.execute(
                """INSERT INTO nexus.isolation_receipts
                (tenant,mission,receipt_id,run_id,attempt_id,sandbox_id,
                 payload_digest,qa_claim,verifier_key_id,outcome,reason)
                VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,'verified',NULL)
                ON CONFLICT DO NOTHING""",
                self.scope.tenant,
                mid,
                expect.receipt_id,
                expect.run_id,
                expect.attempt_id,
                expect.sandbox_id,
                evaluated["payload_digest"],
                evaluated["qa_claim"],
                expect.key_id,
            )
            return evaluated

    async def record_qa_evidence(self, mid, report_digest, verdict):
        """Record independent QA evidence bound to the same mission."""
        if verdict not in ("pass", "fail", "inconclusive"):
            raise Conflict("Invalid QA verdict")
        if not report_digest or not report_digest.startswith("sha256:"):
            raise Conflict("Invalid report digest")
        async with self.transaction() as db:
            m = await db.fetchrow(
                "SELECT * FROM nexus.missions WHERE id=$1 FOR UPDATE", mid
            )
            if not m:
                raise Conflict("Unknown mission")
            await db.execute(
                """INSERT INTO nexus.qa_records(tenant,mission,report_digest,verdict)
                VALUES($1,$2,$3,$4) ON CONFLICT (tenant,mission) DO NOTHING""",
                self.scope.tenant,
                mid,
                report_digest,
                verdict,
            )

    async def advance_code_verified(self, mid):
        """Attempt observed -> code_verified. Fail closed unless ALL gates pass.

        Exit criteria (I4):
        - a verified isolation receipt recorded for this mission;
        - independent QA evidence recorded with verdict='pass';
        - no open attention items for this mission.
        Anything less leaves the mission in 'observed'.
        """
        async with self.transaction() as db:
            m = await db.fetchrow(
                "SELECT * FROM nexus.missions WHERE id=$1 FOR UPDATE", mid
            )
            if not m:
                raise Conflict("Unknown mission")
            if m["state"] != "observed":
                raise Conflict("Mission is not observed")
            receipt = await db.fetchval(
                """SELECT CASE WHEN bool_and(qa_claim='pass') THEN count(*) ELSE 0 END
                FROM nexus.isolation_receipts
                WHERE tenant=$1 AND mission=$2 AND outcome='verified'""",
                self.scope.tenant,
                mid,
            )
            qa = await db.fetchval(
                """SELECT verdict FROM nexus.qa_records
                WHERE tenant=$1 AND mission=$2""",
                self.scope.tenant,
                mid,
            )
            attention = await db.fetchval(
                "SELECT count(*) FROM nexus.attention WHERE mission=$1", mid
            )
            if not receipt or qa != "pass" or attention:
                raise Conflict("Verification gates incomplete")
            await self.advance(
                db,
                m,
                "code_verified",
                "code_verified",
                {
                    "verified_receipt_count": int(receipt),
                    "qa_verdict": qa,
                },
            )
            return True

    async def advance(self, db, m, state, kind, detail):
        require_transition(m["state"], state, kind)
        if state == "needs_review" and state != m["state"]:
            await db.execute(
                "INSERT INTO nexus.attention(tenant,mission,reason) VALUES($1,$2,$3) ON CONFLICT DO NOTHING",
                self.scope.tenant,
                m["id"],
                kind,
            )
        seq = await db.fetchval(
            """UPDATE nexus.missions SET state=$3,version=version+1
            WHERE id=$1 AND version=$2 RETURNING version""",
            m["id"],
            m["version"],
            state,
        )
        if not seq:
            raise Conflict("Concurrent change")
        await self.event(db, m["id"], seq, kind, detail)

    async def decide(
        self, mid, version, action, plan_digest=None, reason=None, *, issue_grant=None, investigation=None
    ):
        async with self.transaction() as db:
            m = await db.fetchrow(
                "SELECT * FROM nexus.missions WHERE id=$1 FOR UPDATE", mid
            )
            if (
                not m
                or m["version"] != version
                or m["state"] not in ("awaiting_plan", "queued")
            ):
                raise Conflict("Stale or terminal mission")
            b = await self.binding(db, m["binding"], action == "cancel")
            if action in ("replan", "investigation") and m["state"] == "awaiting_plan":
                plan = json.loads(
                    await db.fetchval(
                        "SELECT body FROM nexus.plans WHERE mission=$1 AND revision=$2",
                        mid,
                        version,
                    )
                )
                plan.update(revision=version + 1, reason=reason)
                if action == "investigation":
                    if not investigation:
                        raise Conflict("Missing investigation")
                    if plan.get("source_commit") and plan["source_commit"] != investigation["source_sha"]:
                        raise Conflict("Source differs from pinned shadow plan")
                    plan["investigation_digest"] = digest(investigation)
                if plan.get("profile") == "shadow.v1" and (
                    not self.policy
                    or plan["policy_digest"] != digest(self.policy.model_dump())
                ):
                    raise Conflict("Policy changed")
                if plan.get("profile") == "shadow.v1":
                    plan["dispatch_profile"] = digest(dispatch_profile())
                await self.save_plan(db, mid, plan)
                await self.advance(
                    db,
                    m,
                    "awaiting_plan",
                    "mission_replanned",
                    {"digest": digest(plan), **({"investigation": investigation} if investigation else {})},
                )
                return
            if action == "cancel":
                ambiguous = await db.fetchval(
                    "SELECT dispatching FROM nexus.outbox WHERE mission=$1", mid
                )
                await db.execute(
                    "UPDATE nexus.outbox SET state='cancelled',lease=NULL WHERE mission=$1",
                    mid,
                )
                await self.advance(
                    db,
                    m,
                    "needs_review" if ambiguous else "cancelled",
                    "cancel_pending_reconciliation" if ambiguous else "cancelled",
                    {"reason": reason},
                )
                return
            if action != "accept" or m["state"] != "awaiting_plan":
                raise Conflict("Illegal transition")
            plan = await db.fetchval(
                """SELECT body FROM nexus.plans WHERE mission=$1 AND revision=$2
                AND digest=$3 AND expires_at>clock_timestamp()""",
                mid,
                version,
                plan_digest,
            )
            if (
                not plan
                or digest(json.loads(plan)) != plan_digest
                or json.loads(plan)["binding_digest"] != b["digest"]
            ):
                raise Conflict("Plan mismatch or expired")
            body = json.loads(plan)
            if body.get("profile") == "shadow.v1" and (
                not self.policy
                or body["policy_digest"] != digest(self.policy.model_dump())
            ):
                raise Conflict("Policy changed")
            acceptance = {"digest": plan_digest, "reason": reason}
            if body.get("profile") == "shadow.v1":
                if not issue_grant or body.get("dispatch_profile") != digest(
                    dispatch_profile()
                ):
                    raise Conflict("Shadow profile requires fresh review")
                grant = issue_grant()
                await db.execute(
                    "INSERT INTO nexus.dispatch_grants VALUES($1,$2,$3,$4)",
                    self.scope.tenant,
                    mid,
                    version,
                    encode(grant),
                )
                acceptance.update(
                    grant_digest=digest(grant), expires_at=grant["expires_at"]
                )
            await db.execute(
                """INSERT INTO nexus.outbox(tenant,mission,revision,state)
                VALUES($1,$2,$3,'ready')""",
                self.scope.tenant,
                mid,
                version,
            )
            await self.advance(
                db,
                m,
                "queued",
                "plan_accepted",
                acceptance,
            )

    async def claim(self):
        # Lock the attempt counter with the mission so a concurrent claim cannot
        # combine a refreshed mission tuple with the prior outbox lease.
        async with self.transaction() as db:
            s = self.scope
            row = await db.fetchrow(
                """SELECT m.*,o.attempts,o.dispatching,p.body AS plan FROM nexus.missions m
                JOIN nexus.plans p ON p.tenant=m.tenant AND p.mission=m.id
                JOIN nexus.outbox o ON (o.tenant,o.mission)=(m.tenant,m.id)
                JOIN nexus.bindings b ON (b.tenant,b.id)=(m.tenant,m.binding)
                WHERE p.revision=o.revision AND coalesce(p.body->>'profile','observe.v1') IN ('observe.v1','shadow.v1') AND ($4::uuid IS NULL OR m.binding=$4) AND ($4::uuid IS NOT NULL OR coalesce(p.body->>'profile','observe.v1')='observe.v1') AND m.state='queued' AND o.state IN ('ready','leased') AND o.available_at<=clock_timestamp()
                AND b.workspace=$1 AND b.project=$2 AND b.environment=$3
                ORDER BY o.available_at,m.id LIMIT 1 FOR UPDATE OF m,o SKIP LOCKED""",
                s.workspace,
                s.project,
                s.environment,
                self.bound,
            )
            if not row:
                return None
            b = await self.binding(db, row["binding"], True)
            plan = json.loads(row["plan"])
            shadow = plan.get("profile") == "shadow.v1"
            if (
                b["revoked_at"]
                or (self.authority and not await self.authority.job(db, row["id"]))
                or (
                    not self.authority
                    and await db.fetchval(
                        "SELECT true FROM nexus.job_sessions WHERE mission=$1",
                        row["id"],
                    )
                )
                or row["attempts"] >= 3
                or row["dispatching"]
                or (
                    shadow
                    and (
                        not self.policy
                        or plan["policy_digest"] != digest(self.policy.model_dump())
                    )
                )
            ):
                await db.execute(
                    "UPDATE nexus.outbox SET state='dead',lease=NULL WHERE mission=$1",
                    row["id"],
                )
                await self.advance(
                    db,
                    row,
                    "needs_review",
                    "dispatch_blocked",
                    {"attempts": row["attempts"]},
                )
                return None
            lease = uuid4()
            await db.execute(
                """UPDATE nexus.outbox SET state='leased',lease=$2,worker=$3,attempts=attempts+1,
                available_at=clock_timestamp()+interval '45 seconds' WHERE mission=$1""",
                row["id"],
                lease,
                self.actor,
            )
            await self.advance(
                db,
                row,
                "queued",
                "observation_started",
                {"attempt": row["attempts"] + 1},
            )
            await db.execute(
                "INSERT INTO nexus.usage_ledger(tenant,mission,attempt) VALUES($1,$2,$3)",
                s.tenant,
                row["id"],
                row["attempts"] + 1,
            )
            return row["id"], lease, Binding.model_validate_json(b["refs"]), shadow

    async def record_ref(self, db, mid, engine, native):
        await db.execute(
            "INSERT INTO nexus.engine_refs VALUES($1,$2,$3,$4) ON CONFLICT DO NOTHING",
            self.scope.tenant,
            mid,
            engine,
            native,
        )
        if (
            await db.fetchval(
                "SELECT native_id FROM nexus.engine_refs WHERE mission=$1 AND engine=$2",
                mid,
                engine,
            )
            != native
        ):
            raise Conflict("Engine reference mismatch")

    async def check_authority(self, db, mid, stage):
        # The caller holds the mission row lock. Only committed reservations count.
        row = await db.fetchrow(
            """SELECT g.document, p.digest, p.body, e.actor, e.detail
               FROM nexus.dispatch_grants g
               JOIN nexus.outbox o USING (tenant, mission, revision)
               JOIN nexus.plans p USING (tenant, mission, revision)
               JOIN nexus.events e USING (tenant, mission)
               WHERE g.mission=$1 AND e.kind='plan_accepted' AND p.expires_at>clock_timestamp()""",
            mid,
        )
        if not row or not (self.allowed or self.authority):
            raise Rejected("No current grant")
        grant = json.loads(row["document"])
        plan = json.loads(row["body"])
        acceptance = json.loads(row["detail"])
        if (
            digest(plan) != row["digest"]
            or plan.get("dispatch_profile") != digest(dispatch_profile())
            or acceptance.get("digest") != row["digest"]
            or acceptance.get("grant_digest") != digest(grant)
            or not (
                await self.authority.job(db, mid, grant, row["actor"], row["digest"])
                if self.authority
                else self.allowed(grant, row["actor"], mid, row["digest"])
            )
        ):
            raise Rejected("Execution disabled")
        if await db.fetchval(
            "SELECT true FROM nexus.attention WHERE mission=$1 AND reason='reconciliation_required'",
            mid,
        ):
            raise Rejected("Reconciliation required")
        rows = await db.fetch(
            "SELECT kind FROM nexus.events WHERE mission=$1 AND kind=ANY($2::text[]) ORDER BY seq",
            mid,
            [t + "_requested" for t in TOOLS],
        )
        history = tuple(r["kind"].removesuffix("_requested") for r in rows)
        if not (history == TOOLS if stage is None else expected_stage(history, stage)):
            raise Rejected("Unexpected dispatch stage")
        return {"grant_digest": acceptance["grant_digest"], "call": len(history) + 1}

    async def checkpoint(self, mid, lease, stage, previous):
        async with self.transaction() as db:
            m = await db.fetchrow(
                "SELECT * FROM nexus.missions WHERE id=$1 FOR UPDATE", mid
            )
            await self.binding(db, m["binding"])
            if m["state"] != "queued" or not await db.fetchval(
                """UPDATE nexus.outbox SET dispatching=true
                WHERE mission=$1 AND state='leased' AND lease=$2 AND worker=$3 AND available_at>clock_timestamp() RETURNING true""",
                mid,
                lease,
                self.actor,
            ):
                raise Conflict("Lost execution permission")
            trace = await self.check_authority(db, mid, stage)
            if stage == "handrail":
                await self.record_ref(db, mid, "workflo", previous.id)
            elif stage == "readback":
                await self.record_ref(db, mid, "handrail", previous.proposal_id)
            if previous is not None:
                trace["previous_result_digest"] = digest(
                    previous.model_dump(mode="json")
                )
            await self.advance(db, m, "queued", stage + "_requested", trace)

    async def run_once(self):
        job = await self.claim()
        if not job:
            return None
        mid, lease, refs, shadow = job
        permanent = False
        try:
            if shadow:
                result = await execute_shadow(
                    mid,
                    refs,
                    self.engines,
                    self.policy,
                    lambda stage, prev: self.checkpoint(mid, lease, stage, prev),
                )
            else:

                async def recheck(_=None):
                    async with self.transaction() as db:
                        if not await self.authority.job(db, mid):
                            raise Rejected("Review session revoked")

                if self.authority:
                    await recheck()
                result = await observe(
                    refs,
                    *self.engines,
                    before_proposal=recheck if self.authority else None,
                )
        except Rejected:
            result = None
            permanent = True
        except Unavailable:
            result = None
        async with self.transaction() as db:
            m = await db.fetchrow(
                "SELECT * FROM nexus.missions WHERE id=$1 FOR UPDATE", mid
            )
            b = await self.binding(db, m["binding"], True)
            if b["revoked_at"]:
                result = None
            if self.authority and result and not await self.authority.job(db, mid):
                result = None
                permanent = True
            if shadow and result:
                try:
                    await self.check_authority(db, mid, None)
                except Rejected:
                    result = None
                    permanent = True
            attempts = await db.fetchval(
                """UPDATE nexus.outbox SET lease=NULL,
                state=CASE WHEN $3 THEN 'done' WHEN attempts>=3 OR $4 THEN 'dead' ELSE 'ready' END,
                available_at=clock_timestamp()+(power(2,attempts)+random())*interval '1 second'
                WHERE mission=$1 AND lease=$2 AND state='leased' AND worker=$5 AND available_at>clock_timestamp()
                RETURNING attempts""",
                mid,
                lease,
                result is not None,
                permanent or b["revoked_at"] is not None,
                self.actor,
            )
            if not attempts or m["state"] != "queued":
                raise Conflict("Observation no longer current")
            if result:
                await self.record_ref(db, mid, "workflo", result.workflo.id)
                await self.record_ref(db, mid, "handrail", result.handrail.id)
                if result.handrail.preview_digest:
                    await db.execute(
                        "INSERT INTO nexus.evidence_refs VALUES($1,$2,'handrail',$3) ON CONFLICT DO NOTHING",
                        self.scope.tenant,
                        mid,
                        "sha256:" + result.handrail.preview_digest,
                    )
                if result.workflo.evidence.digest:
                    await db.execute(
                        "INSERT INTO nexus.evidence_refs VALUES($1,$2,'workflo',$3) ON CONFLICT DO NOTHING",
                        self.scope.tenant,
                        mid,
                        result.workflo.evidence.digest,
                    )
                await db.execute(
                    "INSERT INTO nexus.observations VALUES($1,$2,$3)",
                    self.scope.tenant,
                    mid,
                    result.model_dump_json(),
                )
                await self.advance(
                    db,
                    m,
                    "observed",
                    "observation_recorded",
                    {
                        "verdict": "unverified",
                        "result_digest": digest(result.model_dump(mode="json")),
                    },
                )
            else:
                state = (
                    "needs_review"
                    if permanent or attempts >= 3 or b["revoked_at"]
                    else "queued"
                )
                await self.advance(
                    db,
                    m,
                    state,
                    "dispatch_requires_reconciliation"
                    if shadow
                    else "observation_unavailable",
                    {"attempt": attempts},
                )
        return mid
