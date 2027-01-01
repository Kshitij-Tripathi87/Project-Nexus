"""Reference scorer: all twenty signed predictions must exist before grading."""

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
    if len(cases) != 20 or len(refs) != 20 or set(refs) != {c["id"] for c in cases}:
        raise ValueError("cohort")
    qakey = (qa_folder / "qa-public.hex").read_text().strip()
    if qakey in keys.values():
        raise ValueError("QA key must be separate")
    verifier = Ed25519PublicKey.from_public_bytes(bytes.fromhex(qakey))
    sealed = []
    for case in cases:
        cid = case["id"]
        doc = json.loads((folder / (cid + ".json")).read_text())
        q = json.loads((qa_folder / (cid + ".json")).read_text())
        verifier.verify(bytes.fromhex(q["signature"]), encode(q["body"]).encode())
        if q["body"]["proposal"] != digest(doc) or q["body"]["case"] != cid:
            raise ValueError("QA binding")
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(keys[case["model"]])).verify(
            bytes.fromhex(doc["signature"]), encode(doc["body"]).encode()
        )
        if doc["public"] != keys[case["model"]] or doc["body"]["case"] != case:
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
        body = doc["body"]
        checked = q["body"]
        if checked["static"] != "FAIL" and checked != audit(
            old, case, doc, keys[case["model"]]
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
                    "model": case["model"],
                    "ref": ref,
                    "receipt": digest(doc),
                    "qa_receipt": digest(q),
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
