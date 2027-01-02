"""Consistency checks on signed shadow-review journals."""

from copy import deepcopy

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nexus.audit import verify_records
from nexus.canonical import digest, encode


def journal(action="agree", status="agree", actor="reviewer", proposer="engineer"):
    identity = {"mission": "mission-1"}
    preview = {"id": "proposal-1"}
    attach = {
        "slot": 1,
        "revision": 1,
        "status": "pending",
        "actor": "engineer",
        "proposer": "engineer",
        "preview": preview,
        "prior_digest": None,
        "result": {"mission": "mission-1", "action": "attach", "status": "pending"},
    }
    review = {
        **deepcopy(attach),
        "revision": 2,
        "prior_digest": digest(attach),
        "actor": actor,
        "proposer": proposer,
        "status": status,
        "result": {"mission": "mission-1", "action": action, "status": status},
    }
    counts = dict.fromkeys(("pending", "agree", "disagree", "stale"), 0)
    counts[status] = 1
    assessment = {
        "schema": "nexus.assessment.v1",
        "identity": identity,
        "authority": "shadow_only",
        "execution_allowed": False,
        "record_set": {
            "authority": "feedback_only",
            "writes": 0,
            "expected": 1,
            "items": [{**review, "event_digest": digest(review)}],
            "counts": counts,
        },
    }
    assessment["facts_digest"] = digest(assessment)
    record = {"assessment": assessment, "history": [attach, review]}
    packet = {
        "schema": "nexus.shadow-records.v1",
        "record": record,
        "record_digest": digest(record),
    }
    key = Ed25519PrivateKey.generate()
    packet["signature"] = key.sign(encode(packet).encode()).hex()
    return packet, key.public_key(), identity


@pytest.mark.parametrize(
    "action,status",
    [
        ("agree", "agree"),
        ("disagree", "disagree"),
        ("agree", "stale"),
        ("disagree", "stale"),
    ],
)
def test_valid_review(action, status):
    assert verify_records(*journal(action, status))["execution_allowed"] is False


@pytest.mark.parametrize(
    "change",
    [
        {"action": "disagree"},
        {"action": "attach"},
        {"action": "refresh"},
        {"proposer": "someone-else"},
        {"status": "stale", "actor": "engineer"},
    ],
)
def test_inconsistent_signed_review(change):
    with pytest.raises(ValueError, match="Broken record history"):
        verify_records(*journal(**change))
