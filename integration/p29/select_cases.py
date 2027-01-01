"""Metadata-only fresh historical cohort; no reference diffs exposed."""

import json
import re
import sys
from pathlib import Path

from integration.p27.prepare import git


def select(root, excluded):
    cases, refs = [], {}
    for name, prefix, count in [
        ("requests", "src/requests/", 3),
        ("flask", "src/flask/", 3),
        ("werkzeug", "src/werkzeug/", 3),
        ("jinja", "src/jinja2/", 3),
        ("build", "src/build/", 2),
        ("tox", "src/tox/", 3),
        ("httpx", "httpx/", 3),
    ]:
        repo = root / name
        selected = 0
        for row in git(
            repo,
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
                or not 20 <= len(title) <= 180
                or not re.search(r"\bfix(?:es|ed)?\b", title, re.IGNORECASE)
            ):
                continue
            if re.search(
                r"security|cve|auth|inject|redirect|cookie|spoof|traversal|malicious|vulnerab|escape|password|proxy|attack|xss|exploit|typo|docstring|typing|mypy|type hint|lint|ruff|\.py\b",
                title,
                re.IGNORECASE,
            ):
                continue
            stats = git(repo, "diff", "--numstat", base, fix, "--", prefix).splitlines()
            if not 1 <= len(stats) <= 2 or not all(
                re.fullmatch(r"\d{1,2}\s+\d{1,2}\s+[\w/]+\.py", s)
                and 0 < sum(map(int, s.split()[:2])) <= 35
                for s in stats
            ):
                continue
            if (
                git(
                    repo,
                    "diff",
                    "--numstat",
                    "--diff-filter=M",
                    base,
                    fix,
                    "--",
                    prefix,
                ).splitlines()
                != stats
            ):
                continue
            selected += 1
            cid = f"{name}-{selected}"
            cases.append(
                {
                    "id": cid,
                    "repo": name,
                    "base": base,
                    "prefix": prefix,
                    "ticket": title,
                }
            )
            refs[cid] = fix
            if selected == count:
                break
        if selected != count:
            raise ValueError(
                f"insufficient metadata candidates: {name} ({selected}/{count})"
            )
    return cases, refs


if __name__ == "__main__":
    root = Path(sys.argv[1])
    excluded = set()
    for folder in ("p27/evidence", "p27/second", "p27/symbol", "p28/evidence/initial"):
        excluded.update(
            json.loads(
                (Path("integration") / folder / "withheld.json").read_text()
            ).values()
        )
    cases, refs = select(root, excluded)
    assert len(cases) == len(set(refs.values())) == 20
    assert not (set(refs.values()) & excluded)
    for i, case in enumerate(cases):
        case["model"] = "3B" if i % 2 == 0 else "7B"
    (root / "cases.json").write_text(json.dumps(cases) + "\n")
    (root / "withheld.json").write_text(json.dumps(refs) + "\n")
    print("20 preregistered, no P27/P28 reference reuse; 10 each for 3B/7B")
