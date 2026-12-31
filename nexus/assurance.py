"""Shadow evidence, one independent opinion per run, and scoped audit projections."""

import argparse
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import UUID

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import Request
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field

from nexus.audit import parse
from nexus.canonical import digest, encode, sign

SCHEMA = "nexus.observer-evidence.v1"


class TraceOpinion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["agree", "disagree"]
    record_digest: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")


def verify(doc, public, tenant, binding, run_id):
    unsigned = dict(doc)
    signature = bytes.fromhex(unsigned.pop("signature"))
    public.verify(signature, encode(unsigned).encode())
    body = doc["record"]
    if (
        doc["schema"] != SCHEMA
        or doc["tenant"] != str(tenant)
        or doc["binding"] != str(binding)
        or body["run"]["id"] != str(run_id)
        or doc["record_digest"] != digest(body)
        or (doc["review"] and doc["review"]["record_digest"] != doc["record_digest"])
    ):
        raise ValueError("Unexpected evidence scope or digest")
    return doc["record_digest"]


def install(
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
):
    scope = (config.scope.tenant, config.binding_id)

    async def review(db, uid):
        row = await db.fetchrow(
            """SELECT reviewer,decision,record_digest,reviewed_at FROM nexus.trace_reviews
            WHERE tenant=$1 AND binding=$2 AND run_id=$3""",
            *scope,
            uid,
        )
        return jsonable_encoder(dict(row)) if row else None

    async def facts(db, uid):
        run = await latest(db, "agent-runs", uid)
        grant = None
        if run.get("consumed_grant"):
            grant = jsonable_encoder(
                await grant_record(db, UUID(run["consumed_grant"]))
            )
            if (
                grant["run_id"] != str(uid)
                or grant["state"] != "consumed"
                or any(
                    grant[k] != run[k]
                    for k in (
                        "actor",
                        "agent_id",
                        "agent_revision",
                        "capability",
                        "plan_digest",
                        "mission_id",
                        "mission_version",
                        "policy_id",
                    )
                )
            ):
                raise Problem(409, "GRANT_LINK_INVALID")
        row = await db.fetchrow(
            """SELECT * FROM nexus.governance WHERE tenant=$1 AND binding=$2
          AND kind='agents' AND id=$3 AND revision=$4""",
            *scope,
            UUID(run["agent_id"]),
            run["agent_revision"],
        )
        if not row:
            raise Problem(409, "MISSING_REGISTRATION")
        agent = view(row)
        policy = await latest(db, "policies", UUID(run["policy_id"]))
        if agent["policy_id"] != policy["id"] or (
            grant
            and (
                agent["state"] != "active"
                or run["capability"]
                not in set(agent["capabilities"]) & set(policy["capabilities"])
            )
        ):
            raise Problem(409, "POLICY_LINK_INVALID")
        return {"run": run, "grant": grant, "registration": agent, "policy": policy}

    def independent(g, body):
        return str(g.actor) not in {
            body["run"]["actor"],
            body["registration"]["owner"],
            body["policy"]["owner"],
        }

    @api.get(prefix + "/evidence")
    async def index(req: Request, g=identity):
        async with access(g) as db:
            rows = await db.fetch(
                """SELECT a.*,r.decision as opinion FROM nexus.governance a
              LEFT JOIN nexus.trace_reviews r ON (r.tenant,r.binding,r.run_id)=(a.tenant,a.binding,a.id)
              WHERE a.tenant=$1 AND a.binding=$2 AND a.kind='agent-runs'
              ORDER BY a.recorded_at DESC,a.id LIMIT 100""",
                *scope,
            )
            return result(req, [dict(view(x), review=x["opinion"]) for x in rows])

    @api.get(prefix + "/evidence/{uid}")
    async def inspect(req: Request, uid: UUID, g=identity):
        async with access(g) as db:
            body = await facts(db, uid)
            opinion = await review(db, uid)
            run = body["run"]
            verdict = (
                "blocked"
                if run["status"] == "denied"
                else "historical"
                if not body["grant"]
                else "missing"
                if run["status"] == "unavailable"
                else "linked"
            )
            return result(
                req,
                {
                    "record": body,
                    "record_digest": digest(body),
                    "review": opinion,
                    "can_review": bool(
                        config.enabled
                        and authorized(g)
                        and independent(g, body)
                        and not opinion
                    ),
                    "finding": verdict,
                },
            )

    @api.get(prefix + "/evidence/{uid}/export")
    async def export_observation(req: Request, uid: UUID, g=identity):
        async with access(g) as db:
            body = await facts(db, uid)
            doc = sign(
                {
                    "schema": SCHEMA,
                    "key_id": config.signing_id,
                    "tenant": str(scope[0]),
                    "binding": str(scope[1]),
                    "synthetic": synthetic,
                    "exported_at": datetime.now(UTC).isoformat(),
                    "record": body,
                    "record_digest": digest(body),
                    "review": await review(db, uid),
                },
                signer,
            )
            verify(doc, signer.public_key(), *scope, uid)
            return result(req, doc)

    @api.post(prefix + "/evidence/{uid}/review")
    async def record_opinion(req: Request, uid: UUID, body: TraceOpinion, g=identity):
        async with access(g, True, True) as db:
            record = await facts(db, uid)
            if not authorized(g) or not independent(g, record):
                raise Problem(403, "INDEPENDENT_REVIEW_REQUIRED")
            if digest(record) != body.record_digest:
                raise Problem(409, "EVIDENCE_CHANGED")
            prior = await review(db, uid)
            if prior:
                if (
                    prior["reviewer"] != str(g.actor)
                    or prior["decision"] != body.decision
                    or prior["record_digest"] != body.record_digest
                ):
                    raise Problem(409, "ALREADY_REVIEWED")
                return result(req, prior)
            await db.execute(
                """INSERT INTO nexus.trace_reviews(tenant,binding,run_id,reviewer,decision,record_digest)
                VALUES($1,$2,$3,$4,$5,$6)""",
                *scope,
                uid,
                g.actor,
                body.decision,
                body.record_digest,
            )
            return result(req, await review(db, uid))

    @api.get(prefix + "/approval-inbox")
    async def previews(req: Request, g=identity):
        async with access(g) as db:
            rows = await db.fetch(
                """SELECT m.id,m.intent,m.version,o.result->'handrail'->>'action_name' AS action,
               o.result->'handrail'->'change'->>'expires_at' AS expires_at,
               (SELECT detail->>'decision' FROM nexus.events WHERE tenant=m.tenant AND mission=m.id
                AND kind='shadow_reviewed' ORDER BY seq DESC LIMIT 1) AS review
               FROM nexus.missions m JOIN nexus.observations o ON o.tenant=m.tenant AND o.mission=m.id
               JOIN LATERAL (SELECT body FROM nexus.plans WHERE tenant=m.tenant AND mission=m.id
                 ORDER BY revision DESC LIMIT 1) p ON true
               WHERE m.tenant=$1 AND m.binding=$2 AND m.state='observed' AND p.body->>'profile'='shadow.v1'
               ORDER BY (o.result->>'observed_at')::timestamptz DESC,m.id LIMIT 100""",
                *scope,
            )
            return result(req, [dict(x) for x in rows])

    @api.get(prefix + "/governance-audit")
    async def audit(req: Request, g=identity):
        async with access(g) as db:
            events = await db.fetch(
                """SELECT * FROM (
              SELECT recorded_at AS at,actor,kind,id,revision,coalesce(body->>'status',body->>'state') AS outcome,
               coalesce(body->>'capability',body->>'name') AS subject FROM nexus.governance WHERE tenant=$1 AND binding=$2
              UNION ALL SELECT recorded_at,actor,'record review',proposal,revision,body->>'status','Record '||chr(64+slot) FROM nexus.shadow_records WHERE tenant=$1 AND binding=$2
              UNION ALL SELECT observed_at,actor,'delivery',id,mission_version,body->>'finding',body->>'repository' FROM nexus.delivery WHERE tenant=$1 AND binding=$2
              UNION ALL SELECT recorded_at,actor,'incident',stream,version,kind,coalesce(body->>'reason','Incident rules') FROM nexus.response_events WHERE tenant=$1 AND binding=$2
              UNION ALL SELECT recorded_at,(body->>'actor')::uuid,'integration',id,1,
                coalesce(body->'drift'->>0,body->>'connection',body->>'event','requested'),'GitHub '||kind
                FROM nexus.integration_events WHERE tenant=$1 AND binding=$2 AND kind<>'claim'
              UNION ALL SELECT issued_at,actor,'grant',id,1,'issued',body->>'capability'
                FROM nexus.read_grants WHERE tenant=$1 AND binding=$2
              UNION ALL SELECT closed_at,actor,'grant',id,2,outcome,body->>'capability'
                FROM nexus.read_grants WHERE tenant=$1 AND binding=$2 AND closed_at IS NOT NULL
              UNION ALL SELECT reviewed_at,reviewer,'trace review',run_id,1,decision,'Observer feedback'
                FROM nexus.trace_reviews WHERE tenant=$1 AND binding=$2
              UNION ALL SELECT e.created_at,e.actor,'mission',m.id,e.seq,coalesce(e.detail->>'decision',e.kind),e.kind
                FROM nexus.events e JOIN nexus.missions m ON (e.tenant,e.mission)=(m.tenant,m.id)
                WHERE m.tenant=$1 AND m.binding=$2
              ) t ORDER BY at DESC,id,kind,revision DESC LIMIT 200""",
                *scope,
            )
            return result(req, [dict(row) for row in events])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--public-key", required=True)
    for name in ("tenant", "binding", "run"):
        parser.add_argument("--" + name, type=UUID, required=True)
    args = parser.parse_args()
    print(
        verify(
            parse(args.file.read_text(encoding="utf8")),
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public_key)),
            args.tenant,
            args.binding,
            args.run,
        )
    )
