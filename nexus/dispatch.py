"""Nexus-only shadow dispatch authority. Never valid as a Workflo or Handrail credential."""

import json
from datetime import UTC, datetime, timedelta

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from nexus.canonical import digest, encode, sign

TOOLS = ("workflo", "handrail", "readback", "proposal_read")
TTL = timedelta(minutes=5)


def profile():
    return {
        "id": "nexus.shadow.dispatch.v1",
        "tools": list(TOOLS),
        "max_calls": len(TOOLS),
        "max_seconds": int(TTL.total_seconds()),
        "delegation": False,
        "filesystem": False,
    }


def expected_stage(history, stage):
    prefix = tuple(history) + (stage,)
    return prefix == TOOLS[: len(prefix)]


def projection(m):
    """Only disclose the reviewed limits and receipts, never the signed credential."""
    if m["plan"].get("dispatch_profile") != digest(profile()):
        return None
    result = {
        **profile(),
        "grant_digest": None,
        "expires_at": None,
        "reserved_calls": 0,
    }
    for event in m["events"]:
        if event["kind"] == "plan_accepted":
            detail = json.loads(event["detail"])
            result.update(
                grant_digest=detail.get("grant_digest"),
                expires_at=detail.get("expires_at"),
            )
        elif event["kind"].removesuffix("_requested") in TOOLS and event[
            "kind"
        ].endswith("_requested"):
            result["reserved_calls"] += 1
    return result


def body(cfg, slot, reviewer, mid, plan, at):
    return {
        "schema_version": "nexus.dispatch-grant.v1",
        "audience": "nexus.shadow.worker",
        "tenant": str(cfg.scope.tenant),
        "workspace": str(cfg.scope.workspace),
        "project": str(cfg.scope.project),
        "environment": str(cfg.scope.environment),
        "binding": str(cfg.binding_id),
        "mission": str(mid),
        "worker": str(cfg.worker_id),
        "reviewer": str(reviewer.actor),
        "session": digest([str(mid), slot]),
        "key_id": cfg.signing_id,
        "plan_digest": plan,
        "policy_digest": digest(cfg.policy.model_dump()),
        "profile_digest": digest(profile()),
        "tools": list(TOOLS),
        "issued_at": at.isoformat(),
        "expires_at": min(
            at + TTL, reviewer.expires, reviewer.step_up_until
        ).isoformat(),
    }


def issue(cfg, reviewer, mid, plan, key, at):
    if (
        not cfg.enabled
        or not cfg.policy
        or not cfg.dispatch_public_hex
        or key.public_key().public_bytes_raw().hex() != cfg.dispatch_public_hex
        or reviewer.role != "reviewer"
        or not reviewer.step_up_until
        or min(reviewer.expires, reviewer.step_up_until) <= at
    ):
        raise ValueError("Dispatch authority unavailable")
    # The authenticated object is the exact entry returned by principal().
    slot = next((k for k, v in cfg.grants.items() if v is reviewer), None)
    if slot is None:
        raise ValueError("Unbound session")
    return sign(body(cfg, slot, reviewer, mid, plan, at), key)


def permitted(cfg, doc, actor, mid, plan, now=None):
    if (
        not cfg.enabled
        or not cfg.policy
        or not cfg.dispatch_public_hex
        or not isinstance(doc, dict)
    ):
        return False
    try:
        now = now or datetime.now(UTC)
        unsigned = {k: v for k, v in doc.items() if k != "signature"}
        key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(cfg.dispatch_public_hex))
        key.verify(bytes.fromhex(doc["signature"]), encode(unsigned).encode())
        start = datetime.fromisoformat(doc["issued_at"])
        end = datetime.fromisoformat(doc["expires_at"])
        if not start <= now < end:
            return False
        return any(
            g.actor == actor
            and g.role == "reviewer"
            and g.step_up_until is not None
            and unsigned == body(cfg, slot, g, mid, plan, start)
            for slot, g in cfg.grants.items()
        )
    except (InvalidSignature, ValueError, KeyError, TypeError, OverflowError):
        return False
