import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from workflo_worker_host.symbol_repair import apply, build, explore

from integration.p29.independent import audit
from integration.p29.qa_gate import report_results, verify_pair
from nexus.canonical import digest, encode

ROOT = Path(__file__).parent / "synthetic-qa"


def test_real_pinned_junit_report_pairs():
    tests = {
        "test_tier::test_active_pro",
        "test_tier::test_enterprise",
        "test_tier::test_bad_input",
        *(
            f"test_tier::test_standard[{case}]"
            for case in (
                "free-active",
                "pro-trial",
                "pro-cancelled",
                "enterprise-cancelled",
                "enterprise-trial",
            )
        ),
    }
    before, after = (
        (ROOT / "before.xml").read_bytes(),
        (ROOT / "after.xml").read_bytes(),
    )
    assert report_results(before, tests, {"test_tier::test_active_pro"}) == tests
    assert report_results(after, tests, set()) == tests
    failure = ET.fromstring(before).find(".//failure").get("message")
    expected = {
        "test_tier::test_active_pro": hashlib.sha256(failure.encode()).hexdigest()
    }
    assert report_results(before, tests, set(expected), expected) == tests
    with pytest.raises(ValueError, match="different baseline assertion"):
        report_results(
            before, tests, set(expected), {"test_tier::test_active_pro": "0" * 64}
        )
    with pytest.raises(ValueError):
        report_results(before, tests, set())
    with pytest.raises(ValueError):
        report_results(after, tests | {"test_tier::not_run"}, set())
    with pytest.raises(ValueError):
        report_results(after.replace(b'skipped="0"', b'skipped="1"'), tests, set())
    with pytest.raises(ValueError):
        report_results(b"<!DOCTYPE x>" + after, tests, set())
    with pytest.raises(ValueError):
        verify_pair({"static": "NOT_RUN"}, b"", b"", b"", before, after, {}, None)


def test_independent_scope_and_candidate_tampering():
    files = {"x.py": "LIMIT = 2\n\ndef route(x):\n    return x + LIMIT\n"}
    case = {"id": "synthetic", "ticket": "LIMIT"}
    indexed = build(files, case["ticket"])
    a = next(d for d in indexed["pool"] if d["text"] == "LIMIT = 2")
    contexts = explore(indexed, a["id"])
    patch = apply(files, contexts, [{"id": a["id"], "replacement": "LIMIT = 3"}])
    body = {
        "case": case,
        "mode": "shadow",
        "execution_allowed": False,
        "snapshot": digest(files),
        "outcome": "PROPOSED",
        "patch": patch,
        "ranked": [
            {k: v for k, v in d.items() if k not in {"text", "context"}}
            for d in indexed["pool"]
        ],
        "selected": [d["id"] for d in contexts],
        "index": {k: v for k, v in indexed.items() if k != "pool"},
    }
    key = Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes_raw().hex()

    def seal(value):
        return {
            "body": value,
            "public": public,
            "signature": key.sign(encode(value).encode()).hex(),
        }

    doc = seal(body)
    checked = audit(files, case, doc, public)
    assert checked["static"] == "PASS" and checked["behavioral"] == "BLOCKED_GATE_B"
    assert checked["candidate_snapshot"] == digest(
        {"x.py": files["x.py"].replace("LIMIT = 2", "LIMIT = 3")}
    )
    with pytest.raises(ValueError):
        audit(files, case, doc, "00" * 32)
    with pytest.raises(InvalidSignature):
        audit(files, case, {**doc, "body": {**body, "execution_allowed": True}}, public)
    altered = json.loads(encode(body))
    altered["patch"][0]["candidate"] = "00" * 32
    with pytest.raises(ValueError, match="candidate hash"):
        audit(files, case, seal(altered), public)
