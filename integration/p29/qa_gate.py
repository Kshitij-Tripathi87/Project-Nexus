"""Admission-only QA contract for future qualified microVM runners.

Never invokes a runner. All expectations and release keys must be independently
authenticated by the operator. Receipt consistency is not release authority.
"""

import hashlib
import re
from datetime import datetime
from xml.etree import ElementTree as ET

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from workflo_schema.contracts.receipt import SignedReceiptV5, decode_dsse_payload

from nexus.audit import parse
from nexus.canonical import digest, encode
from nexus.isolation import Expectations, inspect_receipt


def report_results(raw, tests, failing, failure_messages=None):
    if not raw or len(raw) > 1_100_000 or b"<!" in raw or b"\0" in raw:
        raise ValueError("invalid JUnit")
    root = ET.fromstring(raw.decode())
    if root.tag != "testsuites" or len(root) != 1 or root[0].tag != "testsuite":
        raise ValueError("expected one suite")
    suite = root[0]
    if not 1 <= len(tests) <= 10000 or not failing <= tests:
        raise ValueError("test scope")
    expected = {
        "tests": str(len(tests)),
        "errors": "0",
        "skipped": "0",
        "failures": str(len(failing)),
    }
    if any(suite.get(k) != v for k, v in expected.items()) or len(suite) != len(tests):
        raise ValueError("report totals")
    seen = set()
    for test in suite:
        test_id = test.get("classname", "") + "::" + test.get("name", "")
        if test.tag != "testcase" or test_id not in tests or test_id in seen:
            raise ValueError("test identity")
        seen.add(test_id)
        if test_id in failing:
            if len(test) != 1 or test[0].tag != "failure" or not test[0].get("message"):
                raise ValueError("expected baseline defect")
            if (
                failure_messages is not None
                and hashlib.sha256(test[0].get("message").encode()).hexdigest()
                != failure_messages[test_id]
            ):
                raise ValueError("different baseline assertion")
        elif len(test):
            raise ValueError("unexpected outcome")
    return seen


def verify_pair(
    audit_receipt, gate_raw, before_raw, after_raw, before_xml, after_xml, pins, now
):
    if not isinstance(audit_receipt, dict) or set(audit_receipt) != {
        "body",
        "signature",
    }:
        raise ValueError("signed independent audit required")
    audited = audit_receipt["body"]
    # Identity separation compares canonical public-key material, not raw
    # untrusted spellings (bytes.fromhex also accepts uppercase and spaces).
    keys = [pins[name] for name in ("static_qa_key", "release_key", "proposal_key")]
    if any(
        not isinstance(k, str) or not re.fullmatch(r"[0-9a-f]{64}", k) for k in keys
    ):
        raise ValueError("canonical authority key required")
    if len(set(keys)) != len(keys):
        raise ValueError("distinct authority keys required")
    key = keys[0]
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
        bytes.fromhex(audit_receipt["signature"]), encode(audited).encode()
    )
    if (
        audited["static"] != "PASS"
        or audited["behavioral"] != "BLOCKED_GATE_B"
        or audited["execution_allowed"] is not False
        or audited.get("mode") != "shadow"
    ):
        raise ValueError("unverified candidate")
    before = Expectations.model_validate(pins["before"])
    after = Expectations.model_validate(pins["after"])
    if (
        before.host != after.host
        or before.host == pins["proposal_host"]
        or before.public_hex != after.public_hex
        or before.public_hex in set(keys)
        or before.signer_id != after.signer_id
        or before.signer_id == pins["proposal_signer"]
        or before.organization_id != after.organization_id
        or before.project_id != after.project_id
        or before.run_id != after.run_id
        or any(
            getattr(before, k) == getattr(after, k)
            for k in ("attempt_id", "receipt_id", "sandbox_id")
        )
    ):
        raise ValueError("QA authority separation")
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise ValueError("aware observation time required")
    gate = parse(gate_raw.decode())
    signature = bytes.fromhex(gate.pop("signature"))
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(pins["release_key"])).verify(
        signature, encode(gate).encode()
    )
    if (
        gate
        != {
            "purpose": "nexus.gate-b.v1",
            "host": before.host,
            "qualification": pins["qualification"],
            "verdict": "approved",
            "runtime": before.runtime_image_digest,
            "kernel": before.guest_kernel_digest,
            "rootfs": before.guest_rootfs_digest,
            "expires": pins["gate_expires"],
        }
        or not now.timestamp() < gate["expires"]
    ):
        raise ValueError("gate binding or expiry")
    if any(
        getattr(before, k) != getattr(after, k)
        for k in (
            "runtime_image_digest",
            "guest_kernel_digest",
            "guest_rootfs_digest",
            "execution_policy_digest",
        )
    ):
        raise ValueError("QA runtime mismatch")
    tests = set(pins["tests"])
    failing = set(pins["failing"])
    if (
        not failing
        or len(tests) != len(pins["tests"])
        or len(failing) != len(pins["failing"])
    ):
        raise ValueError("suite must reproduce at least one unique defect")
    if set(pins["failure_messages"]) != failing:
        raise ValueError("expected assertion bindings")
    report_results(before_xml, tests, failing, pins["failure_messages"])
    report_results(after_xml, tests, set())
    previous = None
    for label, expected, document, report, snapshot, verdict in (
        ("before", before, before_raw, before_xml, audited["snapshot"], "fail"),
        ("after", after, after_raw, after_xml, audited["candidate_snapshot"], "pass"),
    ):
        manifest = {
            "purpose": "nexus.p29.qa.v1",
            "case": audited["case"],
            "proposal": audited["proposal"],
            "stage": label,
            "snapshot": snapshot,
            "suite": pins["suite"],
            "report": "sha256:" + hashlib.sha256(report).hexdigest(),
        }
        if (
            expected.source.snapshot_digest != snapshot
            or expected.evidence_manifest_digest != digest(manifest)
        ):
            raise ValueError("QA source/suite/report binding")
        result = inspect_receipt(document, expected, now)
        if result["qa_claim"] != verdict:
            raise ValueError("QA verdict mismatch")
        record = decode_dsse_payload(
            SignedReceiptV5.model_validate(parse(document.decode())).envelope
        )
        if (
            previous is not None
            and datetime.fromisoformat(record.execution_started_at) < previous
        ):
            raise ValueError("QA chronology")
        previous = datetime.fromisoformat(record.issued_at)
    return {
        "receipt_consistency": "pass",
        "behavioral": "verified_report_pair",
        "execution_allowed": False,
        "production_qualified": False,
    }
