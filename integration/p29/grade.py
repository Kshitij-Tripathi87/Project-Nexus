"""Reference scorer: sealed run roster, explicit not-run cases, no inferred success."""

import difflib
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from integration.p27.prepare import git, snapshot
from integration.p29.independent import audit
from nexus.canonical import digest, encode


def grade(root, folder, qa_folder):
    cases = json.loads((folder / "cases.json").read_text())
    refs = json.loads((folder / "withheld.json").read_text())
    keys = json.loads((folder / "worker-keys.json").read_text())
    roster = json.loads((folder / "run-state.json").read_text())
    not_run = roster["not_run"]
    retrieval = {
        r["id"]: r
        for r in map(
            json.loads, (folder / "retrieval-ab.jsonl").read_text().splitlines()
        )
    }
    if (
        set(keys) != set(roster["completed"])
        or set(keys) & set(not_run)
        or set(keys) | set(not_run) != {c["id"] for c in cases}
    ):
        raise ValueError("incomplete sealed roster")
    if len(cases) != 20 or len(refs) != 20 or set(refs) != {c["id"] for c in cases}:
        raise ValueError("cohort")
    qakey = (qa_folder / "qa-public.hex").read_text().strip()
    if qakey in keys.values():
        raise ValueError("QA key must be separate")
    verifier = Ed25519PublicKey.from_public_bytes(bytes.fromhex(qakey))
    sealed = []
    for case in cases:
        cid = case["id"]
        if cid in not_run:
            if (folder / (cid + ".json")).exists() or (
                qa_folder / (cid + ".json")
            ).exists():
                raise ValueError("not-run case has receipt")
            sealed.append((case, None, None))
            continue
        doc = json.loads((folder / (cid + ".json")).read_text())
        q = json.loads((qa_folder / (cid + ".json")).read_text())
        verifier.verify(bytes.fromhex(q["signature"]), encode(q["body"]).encode())
        if q["body"]["proposal"] != digest(doc) or q["body"]["case"] != cid:
            raise ValueError("QA binding")
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(keys[case["id"]])).verify(
            bytes.fromhex(doc["signature"]), encode(doc["body"]).encode()
        )
        if doc["public"] != keys[case["id"]] or doc["body"]["case"] != case:
            raise ValueError("proposal binding")
        sealed.append((case, doc, q))
    for case, doc, q in sealed:
        cid = case["id"]
        ref = refs[cid]
        if git(root / case["repo"], "rev-parse", ref + "^").strip() != case["base"]:
            raise ValueError("reference parent")
        old = snapshot(root, case)
        target = snapshot(root, {**case, "base": ref})
        expected = {p: v for p, v in target.items() if old.get(p) != v}
        if doc is None:
            if retrieval[cid]["snapshot"] != digest(old):
                raise ValueError("retrieval snapshot")
            body = {"outcome": "NOT_RUN", "profile": "not_run"}
            checked = {"static": "NOT_RUN", "behavioral": "BLOCKED_GATE_B"}
            ranked = retrieval[cid]["p29"]
            selected = []
        else:
            body = doc["body"]
            checked = q["body"]
            if checked["static"] != "FAIL" and checked != audit(
                old, case, doc, keys[case["id"]]
            ):
                raise ValueError("independent audit mismatch")
            if body.get("snapshot") != digest(old):
                raise ValueError("snapshot")
            ranked = body.get("ranked", [])
            selected = [r for r in ranked if r["id"] in body.get("selected", [])]
        required = {}
        for path, desired in expected.items():
            spans = set()
            for tag, a, b, _, _ in difflib.SequenceMatcher(
                None, old[path].splitlines(), desired.splitlines(), autojunk=False
            ).get_opcodes():
                if tag != "equal":
                    spans.update(range(a + 1, max(a + 1, b) + 1))
            required[path] = spans

        def complete(contexts, required=required):
            return bool(required) and all(
                lines
                <= {
                    i
                    for r in contexts
                    if r["path"] == path
                    for i in range(r["start"], r["end"] + 1)
                }
                for path, lines in required.items()
            )

        patches = {}
        if checked["static"] == "PASS":
            for patch in body["patch"]:
                lines = old[patch["path"]].split("\n")
                for edit in sorted(
                    patch["edits"], key=lambda v: v["start"], reverse=True
                ):
                    lines[edit["start"] - 1 : edit["end"]] = edit["new"].split("\n")
                patches[patch["path"]] = "\n".join(lines)
        print(
            encode(
                {
                    "id": cid,
                    "model": body.get("actual_model", case["model"]),
                    "requested_model": case["model"],
                    "ref": ref,
                    "receipt": digest(doc) if doc else None,
                    "qa_receipt": digest(q) if q else None,
                    "profile": body.get("profile", "full"),
                    "top_file": bool(ranked and ranked[0]["path"] in expected),
                    "retrieved_file": any(r["path"] in expected for r in ranked),
                    "pool_coverage": complete(ranked),
                    "selected_file": any(r["path"] in expected for r in selected),
                    "coverage": complete(selected),
                    "exact": bool(expected) and patches == expected,
                    "outcome": body["outcome"],
                    "static": checked["static"],
                    "behavioral": checked["behavioral"],
                    "inference_calls": len(body.get("calls", [])),
                }
            )
        )


if __name__ == "__main__":
    grade(*map(Path, sys.argv[1:]))
