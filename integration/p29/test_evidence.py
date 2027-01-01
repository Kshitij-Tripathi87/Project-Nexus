"""CI verifies archived real evidence; it never runs historical source or inference."""

import json
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from nexus.canonical import digest, encode
from nexus.tier_reports import check

ROOT = Path(__file__).parent
EVIDENCE = ROOT / "evidence"


def verify(doc, key):
    pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(key))
    signature = bytes.fromhex(doc["signature"])
    pub.verify(signature, encode(doc["body"]).encode())
    assert doc["body"]["mode"] == "shadow" and doc["body"]["execution_allowed"] is False
    with pytest.raises(InvalidSignature):
        pub.verify(
            signature, encode({**doc["body"], "execution_allowed": True}).encode()
        )


def test_sealed_twenty_case_roster_and_evidence():
    root = EVIDENCE / "primary"
    qa = EVIDENCE / "qa"
    cases = json.loads((root / "cases.json").read_text())
    refs = json.loads((root / "withheld.json").read_text())
    keys = json.loads((root / "worker-keys.json").read_text())
    roster = json.loads((root / "run-state.json").read_text())
    scores = {
        r["id"]: r
        for r in map(json.loads, (root / "grades.jsonl").read_text().splitlines())
    }
    paired = {
        r["id"]: r
        for r in map(json.loads, (root / "retrieval-ab.jsonl").read_text().splitlines())
    }
    ids = {c["id"] for c in cases}
    assert len(ids) == len(set(refs.values())) == len(scores) == len(paired) == 20
    assert set(keys) == set(roster["completed"])
    assert set(keys) | set(roster["not_run"]) == ids
    assert not set(keys) & set(roster["not_run"])
    old = set()
    for path in ("p27/evidence", "p27/second", "p27/symbol", "p28/evidence/initial"):
        old.update(
            json.loads((ROOT.parent / path / "withheld.json").read_text()).values()
        )
    assert not set(refs.values()) & old
    qkey = (qa / "qa-public.hex").read_text().strip()
    assert qkey not in keys.values()
    for case in cases:
        cid = case["id"]
        row = scores[cid]
        assert row["ref"] == refs[cid]
        assert row["behavioral"] == "BLOCKED_GATE_B"
        if cid not in keys:
            assert row["outcome"] == "NOT_RUN" and row["receipt"] is None
            assert not (root / (cid + ".json")).exists()
            continue
        doc = json.loads((root / (cid + ".json")).read_text())
        q = json.loads((qa / (cid + ".json")).read_text())
        verify(doc, keys[cid])
        verify(q, qkey)
        assert doc["public"] == keys[cid] and doc["body"]["case"] == case
        actual = doc["body"].get("actual_model", case["model"])
        assert row["model"] == actual and row["requested_model"] == case["model"]
        assert (
            doc["body"]["model"]
            == {
                "3B": "724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7",
                "7B": "509287f78cb4d4cf6b3843734733b914b2c158e43e22a7f4bf5e963800894d3c",
            }[actual]
        )
        assert row["receipt"] == digest(doc) and row["qa_receipt"] == digest(q)
        assert q["body"]["proposal"] == digest(doc)
        assert row["outcome"] == doc["body"]["outcome"]
        assert row["inference_calls"] == len(doc["body"].get("calls", []))
        assert row["static"] == q["body"]["static"]
        if row["exact"]:
            assert row["static"] == "PASS"


def test_preserved_real_red_green_reports():
    p = ROOT / "synthetic-qa"
    key = Ed25519PublicKey.from_public_bytes(
        bytes.fromhex((p / "public.hex").read_text().strip())
    )
    raw = (p / "receipt.json").read_bytes()
    key.verify(
        bytes.fromhex((p / "signature.hex").read_text()),
        b"nexus.p19.historical.qa.v1\x00" + raw,
    )
    doc = json.loads(raw)
    assert not doc["execution_allowed"] and not doc["production_qualified"]
    import hashlib

    for label in ("before", "after"):
        name = label + ".xml"
        report = (p / name).read_bytes()
        check(report, original=label == "before")
        assert hashlib.sha256(report).hexdigest() == doc["sha256"][name]
