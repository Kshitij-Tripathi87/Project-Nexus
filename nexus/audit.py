"""Verify a redacted Nexus snapshot offline with an independently pinned key."""

import argparse
import json
from copy import copy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from nexus.control import Conflict, digest, encode
from nexus.dispatch import projection
from nexus.events import sign

SCHEMA = "nexus.audit.v1"


def seal(data, kid, key):
    return sign(
        {
            "schema_version": SCHEMA,
            "key_id": kid,
            "manifest": data,
            "digest": digest(data),
        },
        key,
    )


def shadow_review(m):
    for event in m["events"]:
        if event["kind"] == "shadow_reviewed":
            return dict(
                json.loads(event["detail"]),
                reviewer_id=str(event["actor"]),
                reviewed_at=event["created_at"].isoformat(),
            )
    return None


def investigations(m):
    reports = []
    for event in m["events"]:
        if event["kind"] == "mission_replanned":
            report = json.loads(event["detail"]).get("investigation")
            if report:
                reports.append(
                    dict(
                        report,
                        actor_id=str(event["actor"]),
                        recorded_at=event["created_at"].isoformat(),
                        sequence=event["seq"],
                    )
                )
    return reports


async def export(c, mid, kid, key, synthetic):
    async with c.transaction() as db:
        # detail locks this mission for share until the references have been read.
        tx = copy(c)
        tx.db = db
        m = await tx.detail(mid)
        refs = await db.fetch(
            "SELECT engine,digest FROM nexus.evidence_refs WHERE mission=$1 ORDER BY engine,digest",
            mid,
        )
        timeline = [
            {
                "sequence": e["seq"],
                "kind": e["kind"],
                "actor_id": str(e["actor"]),
                "at": e["created_at"].isoformat(),
                "detail_digest": digest(json.loads(e["detail"])),
            }
            for e in m["events"]
        ]
        if not contiguous(timeline, m["version"]) or digest(m["plan"]) != m["digest"]:
            raise Conflict("Incomplete history")
        issued = datetime.now(UTC)
        expires = issued + timedelta(days=1)
        export_id = uuid4()
        doc = seal(
            {
                "export_id": str(export_id),
                "issued_at": issued.isoformat(),
                "expires_at": expires.isoformat(),
                "tenant_id": str(c.scope.tenant),
                "synthetic": synthetic,
                "project_id": str(c.scope.project),
                "environment_id": str(c.scope.environment),
                "mission_id": str(mid),
                "version": m["version"],
                "state": m["state"],
                "aggregate_verdict": "unverified",
                "profile": m["plan"].get("profile", "observe.v1"),
                "plan_digest": m["digest"],
                "source_commit": m["plan"].get("source_commit"),
                "attention": m["attention"],
                "dispatch": projection(m),
                "timeline": timeline,
                "investigations": investigations(m),
                "shadow_review": shadow_review(m),
                "references": [dict(r) for r in refs],
                "observations": m["result"],
                "missing_proofs": ["independent_qa", "deployment", "target_readback"],
            },
            kid,
            key,
        )
        await db.execute(
            """INSERT INTO nexus.exports(tenant,mission,id,actor,version,digest,issued_at,expires_at)
            VALUES($1,$2,$3,$4,$5,$6,$7,$8)""",
            c.scope.tenant,
            mid,
            export_id,
            c.actor,
            m["version"],
            doc["digest"],
            issued,
            expires,
        )
        return doc


def contiguous(events, version):
    return (
        isinstance(events, list)
        and type(version) is int
        and len(events) == version > 0
        and all(
            isinstance(e, dict)
            and type(e.get("sequence")) is int
            and e["sequence"] == n
            for n, e in enumerate(events, 1)
        )
    )


def parse(raw):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError
        return obj

    return json.loads(raw, object_pairs_hook=unique)


def verify(doc, public, tenant, mission, version):
    if (
        not isinstance(doc, dict)
        or set(doc) != {"schema_version", "key_id", "manifest", "digest", "signature"}
        or not isinstance(doc["signature"], str)
    ):
        raise ValueError
    body = {k: v for k, v in doc.items() if k != "signature"}
    try:
        public.verify(bytes.fromhex(doc["signature"]), encode(body).encode())
    except InvalidSignature:
        raise ValueError from None
    m = doc["manifest"]
    if (
        doc["schema_version"] != SCHEMA
        or not isinstance(m, dict)
        or digest(m) != doc["digest"]
        or m.get("tenant_id") != str(tenant)
        or m.get("mission_id") != str(mission)
        or m.get("version") != version
        or not contiguous(m.get("timeline"), m.get("version"))
        or m.get("aggregate_verdict") != "unverified"
    ):
        raise ValueError
    if not all(isinstance(m.get(k), str) for k in ("issued_at", "expires_at")):
        raise ValueError
    start = datetime.fromisoformat(m["issued_at"])
    end = datetime.fromisoformat(m["expires_at"])
    if (
        not start.tzinfo
        or not end.tzinfo
        or not start <= datetime.now(UTC) < end
        or end - start > timedelta(days=1)
    ):
        raise ValueError
    return doc["digest"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--public-key", required=True)
    parser.add_argument("--tenant", type=UUID, required=True)
    parser.add_argument("--mission", type=UUID, required=True)
    parser.add_argument("--version", type=int, required=True)
    parser.add_argument(
        "--assessment-identity",
        type=Path,
        help="Expected identity JSON from the trusted mission record for v2",
    )
    args = parser.parse_args()
    try:
        public = Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public_key))
        with args.manifest.open("rb") as f:
            raw = f.read(16_777_217)
        if len(raw) > 16_777_216:
            raise ValueError
        doc = parse(raw.decode("utf8"))
        if args.assessment_identity:
            expected = parse(args.assessment_identity.read_text(encoding="utf8"))
            if (expected["tenant"], expected["mission"], expected["version"]) != (
                str(args.tenant),
                str(args.mission),
                args.version,
            ):
                raise ValueError
            verify_packet = (
                verify_records
                if doc.get("schema") == "nexus.shadow-records.v1"
                else verify_assessment
            )
            value = verify_packet(doc, public, expected)["facts_digest"]
        else:
            value = verify(doc, public, args.tenant, args.mission, args.version)
    except (
        OSError,
        AttributeError,
        ValueError,
        RecursionError,
        KeyError,
        TypeError,
        InvalidSignature,
    ):
        print(encode({"integrity": "invalid"}))
        return 8
    print(
        encode(
            {"integrity": "valid", "digest": value, "aggregate_verdict": "unverified"}
        )
    )
    return 0


def assessment_packet(a, kid, key):
    """An immutable point-in-time summary, separate from the v1 event archive."""
    return sign(
        {
            "schema": "nexus.assessment-export.v2",
            "key_id": kid,
            "record": a,
            "record_digest": digest(a),
            "complete": False,
            "missing": a["blockers"],
            "limits": {"delivery": 1, "candidate": 1, "incident": 1, "observation": 1},
            "omitted": [
                "event_history",
                "earlier_revisions",
                "provider_payloads",
                "record_history",
                "independent_qa",
                "business_receipts",
            ],
            "truncated": ["history"],
        },
        key,
    )


def verify_assessment(packet, public, identity):
    """Require the expected tenant, scope, mission and revision from the caller."""
    body = {k: v for k, v in packet.items() if k != "signature"}
    public.verify(bytes.fromhex(packet["signature"]), encode(body).encode())
    a = body["record"]
    facts = {k: v for k, v in a.items() if k not in ("evaluated_at", "facts_digest")}
    if (
        body["schema"] != "nexus.assessment-export.v2"
        or a["schema"] != "nexus.assessment.v1"
        or a["identity"] != identity
        or a["authority"] != "shadow_only"
        or a["execution_allowed"] is not False
        or digest(a) != body["record_digest"]
        or digest(facts) != a["facts_digest"]
        or body["complete"] is not False
        or body["missing"] != a["blockers"]
        or not body["omitted"]
        or not body["truncated"]
    ):
        raise ValueError("Assessment context mismatch")
    if a["relationship"] == "reviewed":
        c = a["candidate"]
        if (
            not c["reviewer"]
            or c["reviewer"] == c["proposer"]
            or c["status"] != "reviewed"
            or not c["link"]
            or c["link"] != a["proposable_link"]
            or any(c["link"][k] != v for k, v in identity.items())
            or c["link"]["delivery_digest"] != a["delivery_digest"]
            or c["link"]["candidate_sha"] != a["delivery"]["source_sha"]
        ):
            raise ValueError("Inconsistent candidate")
    return a


def _valid_record_transition(event, previous):
    action = event["result"].get("action")
    status = event["status"]
    if action in ("attach", "refresh"):
        return (
            (action == "attach") == (previous is None)
            and status == "pending"
            and event["actor"] == event["proposer"]
        )
    return (
        action in ("agree", "disagree")
        and status in (action, "stale")
        and previous is not None
        and previous["status"] == "pending"
        and previous["preview"] == event["preview"]
        and previous["proposer"] == event["proposer"]
        and event["actor"] != event["proposer"]
    )


def verify_records(packet, public, identity):
    """Verify a point-in-time journal. No claim about current provider state."""
    body = {k: v for k, v in packet.items() if k != "signature"}
    public.verify(bytes.fromhex(packet["signature"]), encode(body).encode())
    record = body["record"]
    a = record["assessment"]
    group = a["record_set"]
    facts = {k: v for k, v in a.items() if k not in ("evaluated_at", "facts_digest")}
    if (
        body["schema"] != "nexus.shadow-records.v1"
        or digest(record) != body["record_digest"]
        or a["schema"] != "nexus.assessment.v1"
        or a["identity"] != identity
        or a["authority"] != "shadow_only"
        or a["execution_allowed"] is not False
        or digest(facts) != a["facts_digest"]
        or group["authority"] != "feedback_only"
        or group["writes"] != 0
        or not 1 <= len(group["items"]) == group["expected"] <= 5
    ):
        raise ValueError("Record scope mismatch")
    latest = {}
    for event in record["history"]:
        slot = event["slot"]
        if type(slot) is not int or not 1 <= slot <= group["expected"]:
            raise ValueError("Broken record history")
        previous = latest.get(slot)
        if (
            event["revision"] != (previous["revision"] + 1 if previous else 1)
            or event["prior_digest"] != (digest(previous) if previous else None)
            or event["result"]["mission"] != identity["mission"]
            or event["result"]["status"] != event["status"]
            or (previous and previous["preview"]["id"] != event["preview"]["id"])
            or not _valid_record_transition(event, previous)
        ):
            raise ValueError("Broken record history")
        latest[slot] = event
    counts = dict.fromkeys(("pending", "agree", "disagree", "stale"), 0)
    if len(latest) != group["expected"] or len(
        {e["preview"]["id"] for e in latest.values()}
    ) != len(latest):
        raise ValueError("Invalid proposal set")
    for slot, item in enumerate(group["items"], 1):
        event = latest[slot]
        projected = {**event, "event_digest": digest(event)}
        if item["status"] == "stale":
            projected["status"] = "stale"
        if item != projected:
            raise ValueError("Journal head mismatch")
        counts[item["status"]] += 1
    if counts != group["counts"]:
        raise ValueError("Review count mismatch")
    return a


if __name__ == "__main__":
    raise SystemExit(main())
