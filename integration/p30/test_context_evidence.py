"""Validate the archived known-case diagnostic metadata, not repair accuracy."""

import json
from pathlib import Path

ROOT = Path(__file__).parent / "evidence"
P29 = ROOT.parent.parent / "p29/evidence/primary"


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_context_archive_preserves_frozen_inputs_and_no_authority():
    old, new = rows(P29 / "retrieval-ab.jsonl"), rows(ROOT / "context.jsonl")
    assert len(old) == len(new) == 20
    assert len({r["id"] for r in new}) == 20
    for a, b in zip(old, new, strict=True):
        assert a["id"] == b["id"] and a["snapshot"] == b["snapshot"]
        assert b["mode"] == "shadow"
        assert b["execution_allowed"] is False
        assert b["edit_authority"] is False
        assert 0 < len(b["windows"]) <= 48
        assert 0 < b["source_bytes"] <= 96000
        occupied = set()
        for w in b["windows"]:
            assert set(w) == {"path", "start", "end", "base", "digest", "reason"}
            assert 1 <= w["start"] <= w["end"] < w["start"] + 160
            assert len(w["base"]) == len(w["digest"]) == 64
            lines = {(w["path"], i) for i in range(w["start"], w["end"] + 1)}
            assert not occupied & lines
            occupied.update(lines)
        assert len(occupied) == b["source_lines"] <= 1000


def test_scores_bound_to_archive():
    old = rows(P29 / "retrieval-grades.jsonl")
    new = rows(ROOT / "grades.jsonl")
    context = rows(ROOT / "context.jsonl")
    assert len(old) == len(new) == len(context) == 20
    for a, b, c in zip(old, new, context, strict=True):
        assert a["id"] == b["id"] == c["id"]
        assert a["p28"] == b["p28"] and a["p29"] == b["p29"]
        score = b["p30"]
        assert score["source_lines"] == c["source_lines"]
        assert score["source_bytes"] == c["source_bytes"]
        assert score["spans"] == len(c["windows"])
        assert all(
            type(score[k]) is bool for k in ("coverage", "top_file", "retrieved_file")
        )
        assert not score["coverage"] or score["retrieved_file"]
