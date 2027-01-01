"""Known-case diagnostic, not a blind benchmark. No inference or source execution."""

import difflib
import json
import sys
from pathlib import Path

from workflo_worker_host.adaptive_context import assemble, read_context

from integration.p27.prepare import git, snapshot
from nexus.canonical import digest, encode

ARCHIVE = Path(__file__).parents[1] / "p29/evidence/primary"


def predict(root, output):
    cases = json.loads((ARCHIVE / "cases.json").read_text())
    old = {
        r["id"]: r
        for r in map(
            json.loads, (ARCHIVE / "retrieval-ab.jsonl").read_text().splitlines()
        )
    }
    with output.open("x") as stream:
        for case in cases:
            files = snapshot(root, case)
            if digest(files) != old[case["id"]]["snapshot"]:
                raise ValueError("snapshot drift")
            result = assemble(files, case["ticket"])
            for window in result["windows"]:
                read_context(files, window)
            stream.write(
                encode({"id": case["id"], "snapshot": digest(files), **result}) + "\n"
            )
            stream.flush()


def grade(root, predictions, output):
    cases = json.loads((ARCHIVE / "cases.json").read_text())
    refs = json.loads((ARCHIVE / "withheld.json").read_text())
    old = {
        r["id"]: r
        for r in map(
            json.loads, (ARCHIVE / "retrieval-grades.jsonl").read_text().splitlines()
        )
    }
    rows = {r["id"]: r for r in map(json.loads, predictions.read_text().splitlines())}
    if set(rows) != {c["id"] for c in cases}:
        raise ValueError("incomplete roster")
    with output.open("x") as stream:
        for case in cases:
            cid = case["id"]
            ref = refs[cid]
            if git(root / case["repo"], "rev-parse", ref + "^").strip() != case["base"]:
                raise ValueError("reference base")
            files = snapshot(root, case)
            fixed = snapshot(root, {**case, "base": ref})
            if digest(files) != rows[cid]["snapshot"]:
                raise ValueError("snapshot drift")
            required = {}
            for path, target in fixed.items():
                if files.get(path) == target:
                    continue
                required[path] = {
                    i
                    for tag, a, b, _, _ in difflib.SequenceMatcher(
                        None,
                        files[path].splitlines(),
                        target.splitlines(),
                        autojunk=False,
                    ).get_opcodes()
                    if tag != "equal"
                    for i in range(a + 1, max(a + 1, b) + 1)
                }
            windows = rows[cid]["windows"]
            observed = {
                path: {
                    i
                    for w in windows
                    if w["path"] == path
                    for i in range(w["start"], w["end"] + 1)
                }
                for path in required
            }
            score = {
                "top_file": bool(windows and windows[0]["path"] in required),
                "retrieved_file": any(w["path"] in required for w in windows),
                "coverage": bool(required)
                and all(needed <= observed[path] for path, needed in required.items()),
                "spans": len(windows),
                "source_lines": rows[cid]["source_lines"],
                "source_bytes": rows[cid]["source_bytes"],
            }
            stream.write(encode({**old[cid], "p30": score}) + "\n")


if __name__ == "__main__":
    action, *args = sys.argv[1:]
    if action == "predict":
        predict(*map(Path, args))
    elif action == "grade":
        grade(*map(Path, args))
    else:
        raise SystemExit("expected predict or grade")
