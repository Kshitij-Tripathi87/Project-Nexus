"""Post-score repository coverage analysis. Never imported by inference."""

import ast
import difflib
import json
import sys
from pathlib import Path

from integration.p27.prepare import snapshot
from nexus.canonical import encode


def analyze(root, folder):
    cases = json.loads((folder / "cases.json").read_text())
    refs = json.loads((folder / "withheld.json").read_text())
    scores = {
        r["id"]: r
        for r in map(json.loads, (folder / "grades.jsonl").read_text().splitlines())
    }
    for case in cases:
        base = snapshot(root, case)
        fixed = snapshot(root, {**case, "base": refs[case["id"]]})
        unrepresentable = []
        for path, target in fixed.items():
            if base.get(path) == target:
                continue
            old = base[path]
            bounds = [
                (n.lineno, n.end_lineno)
                for n in ast.walk(ast.parse(old))
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            for tag, a, b, _, _ in difflib.SequenceMatcher(
                None, old.splitlines(), target.splitlines(), autojunk=False
            ).get_opcodes():
                if tag != "equal" and not any(
                    lo <= a + 1 and hi >= max(a + 1, b) for lo, hi in bounds
                ):
                    unrepresentable.append(
                        {"path": path, "start": a + 1, "end": max(a + 1, b)}
                    )
        row = scores[case["id"]]
        print(
            encode(
                {
                    "id": case["id"],
                    "outside_function_spans": unrepresentable,
                    "all_spans_function_representable": not unrepresentable,
                    "pool_coverage": row["pool_coverage"],
                    "selected_coverage": row["coverage"],
                    "outcome": row["outcome"],
                }
            )
        )


if __name__ == "__main__":
    analyze(*map(Path, sys.argv[1:]))
