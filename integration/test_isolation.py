"""Synthetic Workflo v5 contracts. These tests do not boot a VM."""

import base64
import json
import sys
from datetime import datetime

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from workflo_schema.contracts.canonical import canonical_bytes, sha256_digest
from workflo_schema.contracts.receipt import (
    ReceiptV5Payload,
    TeardownCheckId,
    default_limitations,
)

from nexus.isolation import Expectations, inspect_receipt, main


def stamp(second):
    return f"2026-12-28T01:00:{second:02d}.000Z"


def example():
    key = Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes_raw()
    scope = {
        "organization_id": "org",
        "project_id": "project",
        "run_id": "run",
        "attempt_id": "attempt",
        "sandbox_id": "sandbox",
        "receipt_id": "receipt",
    }
    pins = {
        name: sha256_digest(name)
        for name in (
            "runtime_image_digest",
            "guest_kernel_digest",
            "guest_rootfs_digest",
        )
    }
    source = {
        "provider": "github",
        "url": "https://github.com/example/fixture",
        "ref": "main",
        "commit": "a" * 40,
        "snapshot_digest": sha256_digest("tree"),
    }
    binding = {
        "execution_policy_digest": sha256_digest("policy"),
        "evidence_manifest_digest": sha256_digest("manifest"),
        "evidence_ledger_root": sha256_digest("ledger"),
    }
    ctx = Expectations(
        **scope,
        **pins,
        **binding,
        source=source,
        signer_id="issuer",
        key_id="key",
        public_hex=public.hex(),
        host="host",
        start=stamp(0),
        deadline=stamp(30),
    )
    receipt = ReceiptV5Payload(
        **scope,
        **binding,
        source=source,
        runtime={"runtime_type": "microvm", **pins},
        execution_started_at=stamp(1),
        execution_completed_at=stamp(8),
        issued_at=stamp(10),
        outcome={
            "execution_status": "completed",
            "qa_verdict": "pass",
            "trust_status": "verified_clean",
            "evidence_validation": "verified",
            "teardown_verification": "verified",
            "receipt_status": "verified",
        },
        finding_summary_digest=sha256_digest("findings"),
        evidence_chain_version=2,
        teardown_verification={
            "verification_id": "cleanup",
            "outcome": "verified_clean",
            "verifier": {
                "component": "host_worker",
                "instance_id": "host",
                "version": "1",
            },
            "checks": [{"check_id": c, "passed": True} for c in TeardownCheckId],
            "observed_at": stamp(9),
        },
        limitations=default_limitations(),
        signer_identity={
            "signer_id": "issuer",
            "key_id": "key",
            "provider": "kms",
            "public_key_fingerprint": sha256_digest(public),
        },
    )
    return ctx, key, receipt.model_dump(mode="json")


def fixture(key, data):
    raw = canonical_bytes(data)
    kind = "application/vnd.workflo.receipt.v5+json"
    sig = key.sign(f"DSSEv1 {len(kind)} {kind} {len(raw)} ".encode() + raw)
    return {
        "envelope": {
            "payload_type": kind,
            "payload": base64.b64encode(raw).decode(),
            "signatures": [{"keyid": "key", "sig": base64.b64encode(sig).decode()}],
        }
    }


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "wrong_key",
        "ambiguous",
        "docker",
        "dirty",
        "guest",
        "missing",
        "duplicate",
        "expired",
        "future",
        "bad_order",
        "short_sha",
        "dev",
        "cancelled",
        "qa_failure",
        "malformed",
        "bad_version",
        "wrong_host",
        "unknown_key",
        "fingerprint",
        "other_ledger",
        "other_image",
        "other_root",
        "unknown_schema",
        "malformed_time",
        "changed_source",
        "wrong_policy",
        "image",
        "wrong_manifest",
        "organization_id",
        "project_id",
        "run_id",
        "attempt_id",
        "sandbox_id",
        "receipt_id",
    ],
)
def test_contract(fault):
    ctx, key, p = example()
    td = p["teardown_verification"]
    if fault in (
        "organization_id",
        "project_id",
        "run_id",
        "attempt_id",
        "sandbox_id",
        "receipt_id",
    ):
        p[fault] = "other"
    if fault == "wrong_key":
        key = Ed25519PrivateKey.generate()
    if fault == "docker":
        p["runtime"]["runtime_type"] = "docker"
    if fault == "dirty":
        td["checks"][0]["passed"] = False
    if fault == "guest":
        td["verifier"]["component"] = "guest_supervisor"
    if fault == "missing":
        td["checks"].pop()
    if fault == "duplicate":
        td["checks"][0] = td["checks"][1]
    if fault == "future":
        p["issued_at"] = stamp(25)
    if fault == "bad_order":
        td["observed_at"] = stamp(5)
    if fault == "short_sha":
        p["source"]["commit"] = "a" * 7
    if fault == "dev":
        p["signer_identity"]["provider"] = "file-dev"
    if fault == "cancelled":
        p["outcome"]["cancelled"] = True
    if fault == "qa_failure":
        p["outcome"]["qa_verdict"] = "fail"
    if fault == "bad_version":
        p["schema_version"] = "2"
    if fault == "wrong_host":
        td["verifier"]["instance_id"] = "other"
    if fault == "unknown_key":
        p["signer_identity"]["key_id"] = "unknown"
    if fault == "fingerprint":
        p["signer_identity"]["public_key_fingerprint"] = sha256_digest("other")
    if fault == "other_ledger":
        p["evidence_ledger_root"] = sha256_digest("other")
    if fault == "other_image":
        p["runtime"]["runtime_image_digest"] = sha256_digest("other")
    if fault == "other_root":
        p["runtime"]["guest_rootfs_digest"] = sha256_digest("other")
    if fault == "unknown_schema":
        p["outcome"]["schema_version"] = "3"
    if fault == "malformed_time":
        p["execution_started_at"] = stamp(65)
    if fault == "changed_source":
        p["source"]["snapshot_digest"] = sha256_digest("other")
    if fault == "wrong_policy":
        p["execution_policy_digest"] = sha256_digest("other")
    if fault == "image":
        p["runtime"]["guest_kernel_digest"] = sha256_digest("other")
    if fault == "wrong_manifest":
        p["evidence_manifest_digest"] = sha256_digest("other")
    doc = fixture(key, p)
    if fault == "ambiguous":
        doc["envelope"]["signatures"] *= 2
    raw = json.dumps(doc).encode() if fault != "malformed" else b"{"
    now = datetime.fromisoformat(stamp(31 if fault == "expired" else 15))
    if fault in {"none", "qa_failure"}:
        result = inspect_receipt(raw, ctx, now)
        assert result["qa_claim"] == p["outcome"]["qa_verdict"]
        assert result["production_qualified"] is False
    else:
        with pytest.raises(ValueError):
            inspect_receipt(raw, ctx, now)


def test_offline_cli_rejects_ambiguous_input(tmp_path, monkeypatch, capsys):
    ctx, key, p = example()
    receipt = tmp_path / "receipt.json"
    pins = tmp_path / "pins.json"
    pins.write_text(ctx.model_dump_json())
    raw = json.dumps(fixture(key, p))
    receipt.write_text('{"envelope":{},' + raw[1:])
    monkeypatch.setattr(
        sys, "argv", ["isolation", str(receipt), "--expectations", str(pins)]
    )
    assert main() == 8
    assert json.loads(capsys.readouterr().out) == {
        "receipt_consistency": "rejected",
        "production_qualified": False,
    }
