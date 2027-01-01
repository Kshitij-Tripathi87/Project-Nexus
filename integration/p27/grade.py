"""Grade an entire sealed batch. No changes to predictions or model retries."""

import difflib
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from integration.p27.prepare import git, snapshot
from nexus.canonical import digest, encode


def verify(bundle, scope):
    body = bundle["body"]
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(bundle["public"])).verify(
        bytes.fromhex(bundle["signature"]), encode(body).encode()
    )
    if body["scope"] != scope or body["execution_allowed"] is not False:
        raise ValueError("authority")
    return body


def grade(root, directory):
    cases = json.loads((directory / "cases.json").read_text())
    cohort = [c["repo"] for c in cases]
    second = cohort in (["jinja", "build", "tox"], ["flask"])
    if not second and cohort != ["requests", "flask", "werkzeug"]:
        raise ValueError("incomplete cohort")
    batches = []
    for case in cases:
        bundle = json.loads((directory / (case["repo"] + ".json")).read_text())
        body = verify(bundle, digest(case))
        batches.append((case, body, digest(bundle)))
    fixes = json.loads((directory / "withheld.json").read_text())
    for case, body, receipt in batches:
        name = case["repo"]
        ref = fixes[name]
        if (
            git(root / name, "rev-parse", ref + "^").strip() != case["base"]
            or git(root / name, "show", "-s", "--format=%s", ref).strip()
            != case["ticket"]
        ):
            raise ValueError("commit mismatch")
        files = snapshot(root, case)
        fixed = snapshot(root, {**case, "base": ref})
        expected = {p: fixed[p] for p in fixed if files.get(p) != fixed[p]}
        if body["outcome"] != "BLOCKED" and body["snapshot"] != digest(files):
            raise ValueError("snapshot mismatch")
        top = []
        for item in body.get("graph", {}).get("ranking", []):
            if item["path"] not in [r["path"] for r in top]:
                top.append(item)
        matched = []
        for hit in top[:2]:
            p = hit["path"]
            if p not in expected:
                continue
            opcodes = difflib.SequenceMatcher(
                None, files[p].splitlines(), fixed[p].splitlines(), autojunk=False
            ).get_opcodes()
            if any(
                tag != "equal"
                and i + 1 <= hit["line"] + (10 if second else 8)
                and max(i + 1, j) >= hit["line"] - (7 if second else 4)
                for tag, i, j, _, _ in opcodes
            ):
                matched.append(p)
        changes = {}
        for edit in body.get("patch", {}).get("changes", []):
            p = edit["path"]
            lines = changes.setdefault(p, files[p].split("\n"))
            i = edit["line"] - 1
            if lines[i] != edit["before"]:
                raise ValueError("patch drift")
            lines[i] = edit["after"]
        output = {p: "\n".join(lines) for p, lines in changes.items()}
        print(
            encode(
                {
                    "repo": name,
                    "fix": ref,
                    "receipt": receipt,
                    "top_file": bool(top and top[0]["path"] in expected),
                    "target_files": sorted(expected),
                    "window_hits": matched,
                    "outcome": body["outcome"],
                    "exact": bool(expected) and output == expected,
                }
            )
        )


if __name__ == "__main__":
    grade(Path(sys.argv[1]), Path(sys.argv[2]))
