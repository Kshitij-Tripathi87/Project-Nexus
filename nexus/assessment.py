"""Shadow-only assessment. All facts in a page share one PostgreSQL statement snapshot."""

import json
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Header, Request
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field

from nexus.canonical import digest, encode
from nexus.delivery import source_pin
from nexus.integrations import pins
from nexus.records import summarize

SQL = """
SELECT m.id,m.version,m.state,p.digest,p.revision,p.body,p.expires_at,
 statement_timestamp() AS evaluated,o.result,
 (SELECT jsonb_agg(t.body ORDER BY t.slot) FROM
   (SELECT DISTINCT ON(slot) slot,body FROM nexus.shadow_records WHERE tenant=m.tenant AND binding=m.binding
    AND mission=m.id AND plan_revision=p.revision ORDER BY slot,revision DESC) t) AS items,
 gap.recorded_at AS failed_at,d.id AS delivery_id,d.observed_at,d.body AS delivery,d.plan_digest,d.mission_version,
 c.body AS candidate,h.body AS health,h.id AS check_id,h.recorded_at AS checked,
 f.detail AS feedback,f.seq,f.created_at,f.actor,
 (SELECT body FROM nexus.response_events WHERE tenant=m.tenant AND binding=m.binding
 AND subject=m.id::text ORDER BY recorded_at DESC,version DESC LIMIT 1) AS incident
FROM nexus.missions m
LEFT JOIN LATERAL (SELECT * FROM nexus.plans WHERE tenant=m.tenant AND mission=m.id
 ORDER BY revision DESC LIMIT 1) p ON true
LEFT JOIN nexus.observations o ON o.tenant=m.tenant AND o.mission=m.id
LEFT JOIN LATERAL (SELECT * FROM nexus.delivery WHERE tenant=m.tenant AND binding=m.binding
 AND mission=m.id ORDER BY observed_at DESC,id LIMIT 1) d ON true
LEFT JOIN nexus.delivery_gaps gap ON gap.tenant=m.tenant AND gap.binding=m.binding AND gap.delivery=d.id
LEFT JOIN LATERAL (SELECT * FROM nexus.candidates WHERE tenant=m.tenant AND binding=m.binding
 AND mission=m.id ORDER BY revision DESC LIMIT 1) c ON true
LEFT JOIN LATERAL (SELECT * FROM nexus.integration_events WHERE tenant=m.tenant AND binding=m.binding
 AND kind='check' AND body->>'delivery'=d.id::text ORDER BY recorded_at DESC,id LIMIT 1) h ON true
LEFT JOIN LATERAL (SELECT * FROM nexus.events WHERE tenant=m.tenant AND mission=m.id
 AND kind='shadow_reviewed' ORDER BY seq DESC LIMIT 1) f ON true
WHERE m.tenant=$1 AND m.binding=$2 AND m.id=ANY($3::uuid[])
"""


def decide(
    *,
    state,
    comparison,
    relationship,
    incident,
    preview,
    feedback,
    expired,
    partial=False,
    eligible=True,
):
    """Ordered reasons. A reviewed relationship is attribution only."""
    issues = []

    def block(reason, action, role="engineer"):
        issues.append((reason, action, role))

    if state == "cancelled":
        block("cancelled", "inspect_history", "reader")
    if partial or state == "needs_review":
        block("needs_human", "reconcile", "reviewer")
    if incident and not incident["resolved"]:
        block("open_incident", "inspect_incident")
    if expired:
        block("plan_expired", "replan")
    if comparison == "plan_missing":
        block("plan_missing", "inspect_history")
    elif comparison != "matched":
        block(comparison, "refresh_delivery")
    if not eligible and comparison == "matched":
        block("source_scope_missing", "inspect_plan")
    if relationship != "reviewed":
        pending = relationship == "proposed"
        block(
            "candidate_" + relationship,
            "review_candidate" if pending else "propose_candidate",
            "reviewer" if pending else "engineer",
        )
    if state == "awaiting_plan":
        block("plan_pending", "review_plan", "reviewer")
    if state == "queued":
        block("observation_pending", "inspect_queue")
    if preview == "stale":
        block("stale_preview", "refresh_preview")
    elif preview == "missing":
        block("preview_missing", "inspect_observation")
    elif not feedback:
        block("feedback_pending", "review_preview", "reviewer")
    block("independent_qa_missing", "inspect_qa_gap")
    return {
        "blockers": [x[0] for x in issues],
        "next_action": issues[0][1],
        "required_role": issues[0][2],
        "authority": "shadow_only",
        "aggregate_verdict": "unverified",
        "execution_allowed": False,
    }


def project(cfg, r):
    now = r["evaluated"]
    plan = json.loads(r["body"] or "{}")
    obs = json.loads(r["result"] or "{}")
    wf, hr = obs.get("workflo") or {}, obs.get("handrail") or {}
    change = hr.get("change")
    preview = "missing"
    deadlines = []
    if change:
        end = datetime.fromisoformat(change["expires_at"])
        deadlines.append(end)
        preview = (
            "current"
            if (
                hr["status"] == "PROPOSED"
                and not hr.get("reconciliation_required")
                and datetime.fromisoformat(change["previewed_at"]) <= now < end
            )
            else "stale"
        )
    feedback = json.loads(r["feedback"] or "{}")
    reviewed = bool(
        feedback
        and preview == "current"
        and feedback.get("plan_digest") == r["digest"]
        and feedback.get("observation_digest") == digest(obs)
        and feedback.get("proposal_id") == hr.get("id")
        and feedback.get("revision") == hr.get("revision")
        and feedback.get("preview_digest") == hr.get("preview_digest")
    )
    case = json.loads(r["incident"] or "null")
    d = json.loads(r["delivery"] or "{}")
    finding = d.get("finding", "no_observation")
    runtime = d.get("runtime") or {}
    if runtime:
        deadlines.append(
            datetime.fromtimestamp(runtime["timestamp"], UTC) + timedelta(seconds=300)
        )
    if not plan:
        finding = "plan_missing"
    elif d:
        if r["plan_digest"] != r["digest"] or r["mission_version"] != r["version"]:
            finding = "mission_changed"
        elif not getattr(cfg, "github", None) or d["config_digest"] != source_pin(cfg):
            finding = "configuration_changed"
        elif r["failed_at"]:
            finding = "provider_unconfirmed"
        elif finding == "matched" and (not runtime or now >= deadlines[-1]):
            finding = "stale_observation"
    sync = None
    if d and getattr(cfg, "github_app", None):
        sync = {"drift": ["refresh_pending"]}
        if r["checked"]:
            health = json.loads(r["health"])
            expiry = r["checked"] + timedelta(seconds=cfg.github_app.interval * 2)
            deadlines.append(expiry)
            drift = (
                health["drift"]
                if health["config"] == pins(cfg) and now < expiry
                else ["refresh_expired"]
            )
            sync = {
                "id": r["check_id"],
                "checked_at": r["checked"],
                "expires_at": expiry,
                "drift": drift,
            }
        if sync["drift"] and finding == "matched":
            finding = sync["drift"][0]
    candidate = json.loads(r["candidate"] or "null")
    identity = jsonable_encoder(
        dict(
            **jsonable_encoder(cfg.scope),
            binding=cfg.binding_id,
            mission=r["id"],
            version=r["version"],
            plan_digest=r["digest"],
            plan_revision=r["revision"],
            policy_digest=plan.get("policy_digest"),
        )
    )
    expired = bool(plan) and now >= r["expires_at"] and r["state"] == "awaiting_plan"
    if plan and r["state"] == "awaiting_plan":
        deadlines.append(r["expires_at"])
    compatible = bool(
        cfg.policy
        and plan.get("profile") == "shadow.v1"
        and digest(cfg.policy.model_dump()) == plan.get("policy_digest")
    )
    if not compatible and preview == "current":
        preview = "stale"
    link = None
    if (
        d
        and compatible
        and finding == "matched"
        and (not case or case["resolved"])
        and not expired
        and r["state"] not in ("cancelled", "needs_review")
    ):
        link = dict(
            **identity,
            delivery_id=str(r["delivery_id"]),
            delivery_digest=digest(d),
            affected_sha=plan["source_commit"],
            incident_revision=[case["id"], case["version"]] if case else None,
            provenance="engineer_confirmation_of_plan_source_and_delivery",
            candidate_sha=d["source_sha"],
            object_format="sha1" if len(d["source_sha"]) == 40 else "sha256",
            **{
                k: d[k]
                for k in (
                    "repository",
                    "repository_id",
                    "workflow_id",
                    "run_id",
                    "attempt",
                )
            },
        )
    relation = "unlinked"
    if candidate:
        relation = (
            candidate["status"] if link and candidate["link"] == link else "invalidated"
        )
    facts = jsonable_encoder(
        dict(
            schema="nexus.assessment.v1",
            identity=identity,
            state=r["state"],
            expires_at=r["expires_at"],
            earliest_expiry=min(deadlines, default=None),
            policy_current=compatible,
            planned_source=plan.get("source_commit"),
            inspected_sha=wf.get("source_commit"),
            candidate=candidate,
            proposable_link=link,
            relationship=relation,
            qa="unproven",
            comparison=finding,
            refresh=sync,
            delivery_id=r["delivery_id"],
            observed_at=r["observed_at"],
            failed_at=r["failed_at"],
            tested_sha=None,
            qa_issuer=None,
            record_set=None,
            business_receipt=None,
            delivery={
                k: d.get(k)
                for k in (
                    "source_sha",
                    "repository",
                    "repository_id",
                    "workflow_id",
                    "run_id",
                    "attempt",
                    "ci",
                    "finding",
                    "build",
                    "runtime",
                )
            }
            if d
            else None,
            delivery_digest=digest(d) if d else None,
            workflo_id=wf.get("id"),
            inspection_digest=(wf.get("evidence") or {}).get("digest"),
            inspected_run=wf.get("run_id"),
            workflo_status=wf.get("status"),
            handrail_id=hr.get("id"),
            handrail_status=hr.get("status"),
            observation_digest=digest(obs) if obs else None,
            preview=preview,
            preview_revision=hr.get("revision"),
            preview_expires_at=change.get("expires_at") if change else None,
            feedback_current=reviewed and compatible,
            feedback={
                "seq": r["seq"],
                "actor": r["actor"],
                "at": r["created_at"],
                "decision": feedback.get("decision"),
            }
            if feedback
            else None,
            incident={
                k: case.get(k)
                for k in (
                    "id",
                    "version",
                    "assignee",
                    "acknowledged",
                    "resolved",
                    "due",
                    "reason",
                    "clear",
                    "checked",
                    "findings",
                    "evidence_digest",
                )
            }
            if case
            else None,
            **decide(
                state=r["state"],
                comparison=finding,
                relationship=relation,
                incident=case,
                preview=preview,
                feedback=reviewed and compatible,
                expired=expired,
                eligible=compatible,
            ),
        )
    )
    current = relation == "reviewed" and finding == "matched"
    regression = d.get("regression") if current else None
    facts["regression"] = regression
    if regression:
        facts["tested_sha"] = d["source_sha"]
        facts["qa_issuer"] = cfg.github.qa_key
    if (
        regression
        and not regression.get("routing")
        and cfg.github.qa_plan_digest == r["digest"]
        and wf.get("status") == "completed"
        and wf.get("source_commit") == d["source_sha"]
        and facts["inspection_digest"]
        and r["state"] == "observed"
    ):
        facts["qa"] = "passed"
        facts["blockers"].remove("independent_qa_missing")
    provider = d.get("provider_status") if current else None
    facts["provider_verification"] = "verified" if provider else "unproven"
    facts["provider_status"] = provider
    if not provider:
        facts["blockers"].append("deployment_provider_unproven")
    facts["source_count"] = len(getattr(cfg, "review_sources", [])) if compatible else 0
    route = (d.get("regression") or {}).get("routing") or {}
    if route.get("external"):
        from nexus.stage_guard import assess

        stage = (
            assess(cfg, facts, now.timestamp()) if current else {"state": "unlinked"}
        )
        facts["stage_guard"] = stage
        if stage.get("expires"):
            deadline = datetime.fromtimestamp(stage["expires"], UTC).isoformat()
            if not facts["earliest_expiry"] or datetime.fromisoformat(
                deadline
            ) < datetime.fromisoformat(facts["earliest_expiry"]):
                facts["earliest_expiry"] = deadline
        if stage["state"] != "matched":
            facts["feedback_current"] = False
            if facts["preview"] == "current":
                facts["preview"] = "stale"
    records = summarize(cfg, facts, r.get("items"), now)
    if records:
        facts["record_set"] = records
        counts = records["counts"]
        facts["blockers"] = [
            b
            for b in facts["blockers"]
            if b not in ("preview_missing", "feedback_pending", "stale_preview")
        ]
        if counts["stale"] or counts["pending"] or counts["disagree"]:
            blocker, step, role = (
                ("stale_records", "refresh_record", "engineer")
                if counts["stale"]
                else (
                    ("record_disagreement", "inspect_feedback", "engineer")
                    if counts["disagree"]
                    else ("records_pending", "review_records", "reviewer")
                )
            )
            facts["blockers"].append(blocker)
            if not any(
                b in facts["blockers"]
                for b in ("cancelled", "needs_human", "open_incident", "plan_expired")
            ):
                facts["blockers"].remove(blocker)
                facts["blockers"].insert(0, blocker)
                facts.update(next_action=step, required_role=role)
        elif facts["next_action"] in (
            "inspect_observation",
            "review_preview",
            "refresh_preview",
        ):
            facts.update(next_action="inspect_qa_gap", required_role="engineer")
    if facts["qa"] == "passed" and facts["next_action"] == "inspect_qa_gap":
        facts["next_action"] = "review_evidence" if provider else "refresh_delivery"
    if facts.get("stage_guard", {}).get("state") not in (None, "matched", "unlinked"):
        facts["blockers"].append("staging_observation_required")
        if not {
            "cancelled",
            "needs_human",
            "open_incident",
            "plan_expired",
        }.intersection(facts["blockers"]):
            facts.update(next_action="refresh_delivery", required_role="engineer")
    return {**facts, "facts_digest": digest(facts), "evaluated_at": now.isoformat()}


async def load_many(db, cfg, ids):
    rows = await db.fetch(SQL, cfg.scope.tenant, cfg.binding_id, ids)
    return {r["id"]: project(cfg, r) for r in rows}


async def load(db, cfg, mid, Problem):
    a = (await load_many(db, cfg, [mid])).get(mid)
    if not a:
        raise Problem(404, "MISSION_NOT_FOUND")
    return a


class Decision(BaseModel, extra="forbid"):
    action: Literal["propose", "review", "reject"]
    facts_digest: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    affected_sha: str = Field(pattern=r"^[0-9a-f]{40}$")
    candidate_sha: str = Field(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
    delivery_id: UUID
    repository_id: int = Field(strict=True, gt=0)
    attempt: int = Field(strict=True, gt=0)


def install(api, prefix, cfg, identity, access, result, Problem, signer, authorized):
    root = prefix + "/missions/{mid}/assessment"
    scope = (cfg.scope.tenant, cfg.binding_id)

    @api.get(root)
    async def assessment(req: Request, mid: UUID, g=identity):
        async with access(g) as db:
            return result(req, await load(db, cfg, mid, Problem))

    @api.get(root + "/export")
    async def manifest(req: Request, mid: UUID, g=identity):
        from nexus.audit import assessment_packet

        async with access(g) as db:
            a = await load(db, cfg, mid, Problem)
            return result(req, assessment_packet(a, cfg.signing_id, signer))

    @api.post(root + "/candidate")
    async def candidate(
        req: Request,
        mid: UUID,
        body: Decision,
        key: Annotated[UUID, Header(alias="Idempotency-Key")],
        g=identity,
    ):
        reviewing = body.action != "propose"
        fp = digest([str(mid), body.model_dump(mode="json")])
        async with access(g, True, reviewing) as db:
            await db.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended($1,0))",
                "app:" + str(cfg.binding_id),
            )
            from nexus.response import lock

            await lock(db, cfg)
            await db.fetchval(
                "SELECT id FROM nexus.missions WHERE tenant=$1 AND binding=$2 AND id=$3 FOR SHARE",
                *scope,
                mid,
            )
            if g.expires <= datetime.now(UTC):
                raise Problem(401, "SESSION_EXPIRED")
            if reviewing and not authorized(g):
                raise Problem(403, "FRESH_REVIEW_REQUIRED")
            prior = await db.fetchrow(
                "SELECT body,fingerprint FROM nexus.candidates WHERE tenant=$1 AND binding=$2 AND actor=$3 AND request_key=$4",
                *scope,
                g.actor,
                key,
            )
            if prior:
                if prior["fingerprint"] != fp:
                    raise Problem(409, "KEY_REUSED")
                return result(req, json.loads(prior["body"]))
            a = await load(db, cfg, mid, Problem)
            link = a["proposable_link"]
            previous = a["candidate"]
            if (
                not link
                or a["facts_digest"] != body.facts_digest
                or any(
                    link[k] != v
                    for k, v in body.model_dump(
                        mode="json", exclude={"action", "facts_digest"}
                    ).items()
                )
            ):
                raise Problem(409, "STALE_CANDIDATE")
            if reviewing and (
                a["relationship"] != "proposed" or previous["proposer"] == str(g.actor)
            ):
                raise Problem(409, "INDEPENDENT_REVIEW_REQUIRED")
            entry = {
                "link": link,
                "revision": previous["revision"] + 1 if previous else 1,
                "previous_digest": digest(previous) if previous else None,
                "status": {
                    "propose": "proposed",
                    "review": "reviewed",
                    "reject": "rejected",
                }[body.action],
                "proposer": previous["proposer"] if reviewing else str(g.actor),
                "proposed_at": previous["proposed_at"]
                if reviewing
                else a["evaluated_at"],
                "reviewer": str(g.actor) if reviewing else None,
                "recorded_at": a["evaluated_at"],
                "reviewed_facts": body.facts_digest,
            }
            await db.execute(
                """INSERT INTO nexus.candidates
                (tenant,binding,mission,revision,actor,request_key,fingerprint,body)
                VALUES($1,$2,$3,$4,$5,$6,$7,$8)""",
                *scope,
                mid,
                entry["revision"],
                g.actor,
                key,
                fp,
                encode(entry),
            )
            return result(req, entry)
