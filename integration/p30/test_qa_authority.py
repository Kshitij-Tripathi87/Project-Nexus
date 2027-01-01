"""Real-key adversarial checks. No microVM is represented as having run."""

from datetime import UTC, datetime

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from integration.p29.qa_gate import verify_pair
from integration.test_isolation import example
from nexus.canonical import encode


def public(key):
    return key.public_key().public_bytes_raw().hex()


def inputs():
    static = Ed25519PrivateKey.generate()
    before, _, _ = example()
    after = before.model_copy(
        update={
            "attempt_id": "attempt2",
            "receipt_id": "receipt2",
            "sandbox_id": "sandbox2",
        }
    )
    body = {
        "static": "PASS",
        "behavioral": "BLOCKED_GATE_B",
        "execution_allowed": False,
        "mode": "shadow",
    }
    receipt = {"body": body, "signature": static.sign(encode(body).encode()).hex()}
    pins = {
        "static_qa_key": public(static),
        "release_key": public(Ed25519PrivateKey.generate()),
        "proposal_key": public(Ed25519PrivateKey.generate()),
        "proposal_host": "different-host",
        "proposal_signer": "different-issuer",
        "before": before.model_dump(mode="json"),
        "after": after.model_dump(mode="json"),
    }
    return receipt, pins


def attempt(receipt, pins):
    # Invalid downstream gate intentionally: the authority check must reject
    # before reading it. No fabricated passing microVM qualification.
    return verify_pair(receipt, b"invalid", b"", b"", b"", b"", pins, datetime.now(UTC))


@pytest.mark.parametrize("field", ["release_key", "proposal_key", "static_qa_key"])
def test_noncanonical_key_encoding_rejected(field):
    receipt, pins = inputs()
    pins[field] = pins[field].upper()
    with pytest.raises(ValueError, match="canonical authority key"):
        attempt(receipt, pins)


def test_runtime_cannot_use_static_auditor_key():
    receipt, pins = inputs()
    for name in ("before", "after"):
        pins[name]["public_hex"] = pins["static_qa_key"]
    with pytest.raises(ValueError, match="QA authority separation"):
        attempt(receipt, pins)


def test_release_and_proposal_must_use_distinct_keys():
    receipt, pins = inputs()
    pins["release_key"] = pins["proposal_key"]
    with pytest.raises(ValueError, match="distinct authority keys"):
        attempt(receipt, pins)
