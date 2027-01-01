"""Score matching P28/P29 retrieval on the same sealed historical input cohort."""

import difflib
import json
import sys
from pathlib import Path

from integration.p27.prepare import git, snapshot
from nexus.canonical import digest, encode


def grade(root, folder):
    cases = json.loads((folder / "cases.json").read_text())
    refs = json.loads((folder / "withheld.json").read_text())
    rows = {
        r["id"]: r
        for r in map(
            json.loads, (folder / "retrieval-ab.jsonl").read_text().splitlines()
        )
    }
    if len(cases) != len(rows) or len(cases) != 20:
        raise ValueError("cohort")
    for case in cases:
        cid = case["id"]
        ref = refs[cid]
        if git(root / case["repo"], "rev-parse", ref + "^").strip() != case["base"]:
            raise ValueError("reference base")
        files = snapshot(root, case)
        fixed = snapshot(root, {**case, "base": ref})
        if rows[cid]["snapshot"] != digest(files):
            raise ValueError("snapshot")
        required = {}
        for path, target in fixed.items():
            if files.get(path) == target:
                continue
            required[path] = {
                i
                for tag, a, b, _, _ in difflib.SequenceMatcher(
                    None, files[path].splitlines(), target.splitlines(), autojunk=False
                ).get_opcodes()
                if tag != "equal"
                for i in range(a + 1, max(a + 1, b) + 1)
            }
        row = {"id": cid}
        for protocol in ("p28", "p29"):
            ranked = rows[cid][protocol]
            row[protocol] = {
                "top_file": bool(ranked and ranked[0]["path"] in required),
                "retrieved_file": any(d["path"] in required for d in ranked),
                "coverage": bool(required)
                and all(
                    needed
                    <= {
                        i
                        for d in ranked
                        if d["path"] == path
                        for i in range(d["start"], d["end"] + 1)
                    }
                    for path, needed in required.items()
                ),
                "spans": len(ranked),
                "source_lines": sum(d["end"] - d["start"] + 1 for d in ranked),
            }
        print(encode(row))


if __name__ == "__main__":
    grade(*map(Path, sys.argv[1:]))
