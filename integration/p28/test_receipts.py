"""Verify actual archived model receipts without running inference in CI."""

import json
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from nexus.canonical import digest, encode

ROOT = Path(__file__).parent / "evidence"


def read_receipt(path):
    doc = json.loads(path.read_text())
    body = doc["body"]
    key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(doc["public"]))
    signature = bytes.fromhex(doc["signature"])
    key.verify(signature, encode(body).encode())
    assert body["mode"] == "shadow" and body["execution_allowed"] is False
    altered = {**body, "execution_allowed": True}
    with pytest.raises(InvalidSignature):
        key.verify(signature, encode(altered).encode())
    return doc


def test_primary_cohort_and_recorded_scores():
    root = ROOT / "initial"
    cases = json.loads((root / "cases.json").read_text())
    grades = {
        r["id"]: r
        for r in map(json.loads, (root / "grades.jsonl").read_text().splitlines())
    }
    assert len(cases) == len(grades) == 20
    for case in cases:
        doc = read_receipt(root / (case["id"] + ".json"))
        body = doc["body"]
        row = grades[case["id"]]
        assert body["case"] == case and row["receipt"] == digest(doc)
        assert row["outcome"] == body["outcome"]
        assert row["inference_calls"] == len(body.get("calls", []))
    assert sum(r["top_file"] for r in grades.values()) == 11
    assert sum(r["retrieved_file"] for r in grades.values()) == 19
    assert sum(r["pool_coverage"] for r in grades.values()) == 9
    assert sum(r["exact"] for r in grades.values()) == 0


def test_retry_and_indexed_receipts_are_shadow_only():
    for group in ("retry", "indexed"):
        for p in (ROOT / group).glob("*.json"):
            if p.name in {"cases.json", "withheld.json"}:
                continue
            read_receipt(p)
