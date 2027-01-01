"""Metadata-only sampler, with no reference diff inspection."""

import json
import re
import sys
from pathlib import Path

from integration.p27.prepare import git


def select(root, excluded):
    result = []
    refs = {}
    for name, prefix, count in (
        ("requests", "src/requests/", 3),
        ("flask", "src/flask/", 4),
        ("werkzeug", "src/werkzeug/", 4),
        ("jinja", "src/jinja2/", 3),
        ("build", "src/build/", 3),
        ("tox", "src/tox/", 3),
    ):
        chosen = 0
        for row in git(
            root / name,
            "log",
            "--no-merges",
            "--before=2026-06-01T00:00:00Z",
            "--format=%H %P %s",
            "--",
            prefix,
        ).splitlines():
            fix, base, title = row.split(" ", 2)
            if (
                fix in excluded
                or not 22 <= len(title) <= 180
                or not re.search(r"\bfix(es|ed)?\b", title, re.IGNORECASE)
            ):
                continue
            if re.search(
                r"security|cve|auth|inject|redirect|cookie|spoof|traversal|malicious|vulnerab|escape|password|proxy|attack|xss|exploit|typo|docstring|typing|mypy|type hint|lint|ruff|\.py\b",
                title,
                re.IGNORECASE,
            ):
                continue
            stats = git(
                root / name, "diff", "--numstat", base, fix, "--", prefix
            ).splitlines()
            if not 1 <= len(stats) <= 2 or not all(
                re.fullmatch(r"[1-9]\s+[1-9]\s+[\w/]+\.py", s) for s in stats
            ):
                continue
            key = f"{name}-{chosen + 1}"
            result.append(
                {
                    "id": key,
                    "repo": name,
                    "base": base,
                    "prefix": prefix,
                    "ticket": title,
                }
            )
            refs[key] = fix
            chosen += 1
            if chosen == count:
                break
        if chosen != count:
            raise ValueError(f"insufficient cases: {name}")
    for i, case in enumerate(result):
        case["model"] = "1.5B" if i % 2 == 0 else "3B"
    return result, refs


if __name__ == "__main__":
    root = Path(sys.argv[1])
    excludes = set()
    for d in ("evidence", "second", "symbol"):
        excludes.update(
            json.loads(Path("integration/p27", d, "withheld.json").read_text()).values()
        )
    result, refs = select(root, excludes)
    assert len(result) == 20 and len(set(refs.values())) == 20
    (root / "cases.json").write_text(json.dumps(result))
    (root / "withheld.json").write_text(json.dumps(refs))
