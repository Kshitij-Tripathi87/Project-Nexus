"""Offline reference scoring. Open references only after all twenty receipts exist."""

import difflib
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from integration.p27.prepare import git, snapshot
from nexus.canonical import digest, encode


def grade(root, folder, *, expected_count=20):
    cases = json.loads((folder / "cases.json").read_text())
    refs = json.loads((folder / "withheld.json").read_text())
    if (
        len(cases) != expected_count
        or len(refs) != expected_count
        or {c["id"] for c in cases} != set(refs)
    ):
        raise ValueError("cohort")
    verified = []
    for case in cases:
        doc = json.loads((folder / (case["id"] + ".json")).read_text())
        body = doc["body"]
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(doc["public"])).verify(
            bytes.fromhex(doc["signature"]), encode(body).encode()
        )
        if (
            body["case"] != case
            or body.get("mode") != "shadow"
            or body["execution_allowed"] is not False
        ):
            raise ValueError("scope")
        verified.append((case, body, digest(doc)))
    for case, b, receipt in verified:
        ref = refs[case["id"]]
        if git(root / case["repo"], "rev-parse", ref + "^").strip() != case["base"]:
            raise ValueError("reference")
        old = snapshot(root, case)
        fixed = snapshot(root, {**case, "base": ref})
        expected = {p: v for p, v in fixed.items() if old.get(p) != v}
        if "snapshot" in b and b["snapshot"] != digest(old):
            raise ValueError("snapshot")
        ranked = b.get("ranked", [])
        selected = [r for r in ranked if r["id"] in b.get("selected", [])]
        correct = []
        pool_correct = []
        for p, target in expected.items():
            delta = [
                (i + 1, max(i + 1, j))
                for tag, i, j, _, _ in difflib.SequenceMatcher(
                    None, old[p].splitlines(), target.splitlines(), autojunk=False
                ).get_opcodes()
                if tag != "equal"
            ]
            if all(
                any(
                    r["path"] == p and r["start"] <= a and r["end"] >= z
                    for r in selected
                )
                for a, z in delta
            ):
                correct.append(p)
            if all(
                any(
                    r["path"] == p and r["start"] <= a and r["end"] >= z for r in ranked
                )
                for a, z in delta
            ):
                pool_correct.append(p)
        patches = {}
        for p in b.get("patch", []):
            lines = old[p["path"]].split("\n")
            for e in reversed(p["edits"]):
                lines[e["start"] - 1 : e["end"]] = (
                    e["new"].split("\n") if e["new"] else []
                )
            patches[p["path"]] = "\n".join(lines)
            from hashlib import sha256

            if sha256(patches[p["path"]].encode()).hexdigest() != p["candidate"]:
                raise ValueError("candidate")
        print(
            encode(
                {
                    "id": case["id"],
                    "model": case["model"],
                    "ref": ref,
                    "receipt": receipt,
                    "top_file": bool(ranked and ranked[0]["path"] in expected),
                    "retrieved_file": any(r["path"] in expected for r in ranked),
                    "pool_coverage": bool(expected)
                    and set(pool_correct) == set(expected),
                    "selected_file": any(r["path"] in expected for r in selected),
                    "coverage": bool(expected) and set(correct) == set(expected),
                    "exact": bool(expected) and patches == expected,
                    "outcome": b["outcome"],
                    "inference_calls": len(b.get("calls", [])),
                }
            )
        )


if __name__ == "__main__":
    grade(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        expected_count=int(sys.argv[3]) if len(sys.argv) == 4 else 20,
    )
