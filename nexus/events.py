"""Ed25519 signed internal events. Engine facts are advisory and never grant authority."""

import json
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import AwareDatetime, BaseModel, Field

from nexus.control import Conflict, digest, encode


class InvalidEvent(Exception):
    pass


class Fact(BaseModel, extra="forbid"):
    native_id: UUID
    event_type: Literal[
        "workflo.step.completed",
        "handrail.preview.ready",
        "handrail.reconciliation.required",
    ]
    evidence_digest: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")


class Envelope(BaseModel, extra="forbid"):
    schema_version: Literal["1.0"]
    audience: Literal["nexus"]
    key_id: str = Field(min_length=1, max_length=80)
    source_engine: Literal["workflo", "handrail"]
    tenant_id: UUID
    mission_id: UUID
    event_id: UUID
    sequence: int = Field(strict=True, ge=1, le=2**63 - 1)
    occurred_at: AwareDatetime
    payload: Fact
    payload_digest: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    signature: str = Field(pattern=r"^[a-f0-9]{128}$")


def sign(body, key):
    return {**body, "signature": key.sign(encode(body).encode()).hex()}


def verify(event, keys, tenant):
    body = event.model_dump(mode="json", exclude={"signature"})
    source = event.source_engine
    key = keys.get((source, event.key_id))
    if not isinstance(key, Ed25519PublicKey) or event.tenant_id != tenant:
        raise InvalidEvent
    try:
        key.verify(bytes.fromhex(event.signature), encode(body).encode())
    except InvalidSignature:
        raise InvalidEvent from None
    if (
        digest(body["payload"]) != event.payload_digest
        or not event.payload.event_type.startswith(source + ".")
        or (event.occurred_at - datetime.now(UTC)).total_seconds() > 60
    ):
        raise InvalidEvent
    return digest(body)


async def ingest(c, event, keys, binding_id):
    fingerprint = verify(event, keys, c.scope.tenant)
    mid = event.mission_id
    source = event.source_engine
    async with c.transaction() as db:
        await db.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended($1,0))", str(event.event_id)
        )
        m = await db.fetchrow(
            "SELECT * FROM nexus.missions WHERE id=$1 FOR UPDATE", mid
        )
        if not m or m["binding"] != binding_id:
            raise InvalidEvent
        await c.binding(db, m["binding"])
        prior = await db.fetchval(
            "SELECT event_digest FROM nexus.inbox WHERE engine=$1 AND event_id=$2",
            source,
            event.event_id,
        )
        if prior:
            if prior != fingerprint:
                raise Conflict("Conflicting event")
            return {"duplicate": True}
        if (datetime.now(UTC) - event.occurred_at).total_seconds() > 86400:
            raise InvalidEvent
        ref = await db.fetchval(
            "SELECT native_id FROM nexus.engine_refs WHERE mission=$1 AND engine=$2",
            mid,
            source,
        )
        if ref != event.payload.native_id:
            raise InvalidEvent
        if event.payload.event_type != "handrail.reconciliation.required":
            recorded = await db.fetchval(
                "SELECT digest FROM nexus.evidence_refs WHERE mission=$1 AND engine=$2 LIMIT 1",
                mid,
                source,
            )
            if recorded and recorded != event.payload.evidence_digest:
                raise InvalidEvent
        seq = await db.fetchval(
            "SELECT coalesce(max(seq),0)+1 FROM nexus.inbox WHERE mission=$1 AND engine=$2",
            mid,
            source,
        )
        if event.sequence != seq:
            raise Conflict("Event sequence gap")
        await db.execute(
            """INSERT INTO nexus.inbox(tenant,mission,engine,native_id,event_id,seq,event_digest,envelope)
            VALUES($1,$2,$3,$4,$5,$6,$7,$8)""",
            c.scope.tenant,
            mid,
            source,
            ref,
            event.event_id,
            seq,
            fingerprint,
            event.model_dump_json(),
        )
        await db.execute(
            "INSERT INTO nexus.evidence_refs VALUES($1,$2,$3,$4) ON CONFLICT DO NOTHING",
            c.scope.tenant,
            mid,
            source,
            event.payload.evidence_digest,
        )
        if event.payload.event_type == "handrail.reconciliation.required":
            await db.execute(
                """INSERT INTO nexus.attention(tenant,mission,reason) VALUES($1,$2,'reconciliation_required')
                ON CONFLICT DO NOTHING""",
                c.scope.tenant,
                mid,
            )
        # Append to the ordered feed without changing terminal outcome or accepting any plan.
        await c.advance(
            db,
            m,
            m["state"],
            event.payload.event_type,
            {
                "source": source,
                "source_event_id": str(event.event_id),
                "evidence_digest": event.payload.evidence_digest,
            },
        )
        return {"duplicate": False}


async def feed(c, mid, cursor, limit, key_id, key, binding_id):
    async with c.transaction() as db:
        binding = await db.fetchval(
            "SELECT binding FROM nexus.missions WHERE id=$1", mid
        )
        if binding != binding_id:
            raise Conflict("Unknown mission")
        await c.binding(db, binding, True)
        rows = await db.fetch(
            """SELECT * FROM nexus.events WHERE mission=$1 AND seq>$2
            ORDER BY seq LIMIT $3""",
            mid,
            cursor,
            limit + 1,
        )
        events = []
        for r in rows[:limit]:
            payload = json.loads(r["detail"])
            body = {
                "schema_version": "1.0",
                "audience": "nexus.projection",
                "source_engine": "nexus",
                "key_id": key_id,
                "tenant_id": str(c.scope.tenant),
                "mission_id": str(mid),
                "event_id": str(r["event_id"]),
                "sequence": r["seq"],
                "aggregate_version": r["seq"],
                "event_type": r["kind"],
                "actor_id": str(r["actor"]),
                "occurred_at": r["created_at"].isoformat(),
                "payload": payload,
                "payload_digest": digest(payload),
            }
            # Materialize once for stable at-least-once delivery across key rotation.
            await db.execute(
                "INSERT INTO nexus.deliveries VALUES($1,$2,$3) ON CONFLICT DO NOTHING",
                c.scope.tenant,
                r["event_id"],
                encode(sign(body, key)),
            )
            events.append(
                json.loads(
                    await db.fetchval(
                        "SELECT envelope FROM nexus.deliveries WHERE event_id=$1",
                        r["event_id"],
                    )
                )
            )
        return events, events[-1]["sequence"] if len(rows) > limit else None
