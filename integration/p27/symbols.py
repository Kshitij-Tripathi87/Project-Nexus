"""Separate symbol-named stratum. Use only metadata and pre-fix definitions."""

import json
import re
import sys
from pathlib import Path

from integration.p27.prepare import git, snapshot


def select(root, name):
    prefix = "src/" + name + "/"
    for row in git(
        root / name,
        "log",
        "--no-merges",
        "--before=2024-01-01T00:00:00Z",
        "--format=%H %P %s",
        "--",
        prefix,
    ).splitlines():
        fix, base, title = row.split(" ", 2)
        if not 20 <= len(title) <= 150 or not re.search(
            r"\bfix(es)?\b", title, re.IGNORECASE
        ):
            continue
        if re.search(
            r"security|cve|auth|inject|redirect|cookie|spoof|traversal|malicious|vulnerab|escape|password|proxy|attack|xss|exploit|typo|docstring|typing|mypy|type hint|lint|ruff|\.py\b",
            title,
            re.IGNORECASE,
        ):
            continue
        symbols = set(re.findall(r"\b[a-zA-Z]\w*_\w+\b", title))
        if not symbols:
            continue
        stats = git(
            root / name, "diff", "--numstat", base, fix, "--", prefix
        ).splitlines()
        if not 1 <= len(stats) <= 2 or not all(
            re.fullmatch(r"[1-4]\s+[1-4]\s+[\w/]+\.py", s) for s in stats
        ):
            continue
        case = {"repo": name, "base": base, "prefix": prefix, "ticket": title}
        if any(
            "def " + sym + "(" in text
            for sym in symbols
            for text in snapshot(root, case).values()
        ):
            return case, fix
    raise ValueError(name)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    cases = []
    refs = {}
    for name in ("flask",):
        case, refs[name] = select(root, name)
        cases.append(case)
    (root / "cases.json").write_text(json.dumps(cases))
    (root / "withheld.json").write_text(json.dumps(refs))
