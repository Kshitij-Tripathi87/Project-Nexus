"""Pre-register one case per repository. Do not print subjects or reveal target files."""

import json
import re
import subprocess
import sys
from pathlib import Path


def git(repo, *args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", repo, *args], timeout=60
    ).decode()


def select(root, name):
    repo = root / name
    prefix = {"jinja": "src/jinja2/", "tomlkit": "tomlkit/", "httpx": "httpx/"}.get(
        name, f"src/{name}/"
    )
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
        if not 32 <= len(title) <= 145 or not re.search(
            r"\bfix(es)?\b", title, re.IGNORECASE
        ):
            continue
        if re.search(
            r"security|cve|auth|inject|redirect|cookie|spoof|traversal|malicious|vulnerab|escape|password|proxy|attack|xss|exploit|typo|docstring|typing|mypy|type hint|lint|ruff|\.py\b",
            title,
            re.IGNORECASE,
        ):
            continue
        stats = git(repo, "diff", "--numstat", base, fix, "--", prefix).splitlines()
        if not 1 <= len(stats) <= 2:
            continue
        if not all(re.fullmatch(r"[1-4]\s+[1-4]\s+[\w/]+\.py", s) for s in stats):
            continue
        return {"repo": name, "base": base, "prefix": prefix, "ticket": title}, fix
    raise ValueError("no case")


def snapshot(root, case):
    repo = root / case["repo"]
    base = case["base"]
    paths = git(
        repo, "ls-tree", "-r", "--name-only", base, "--", case["prefix"]
    ).splitlines()
    return {
        p: git(repo, "cat-file", "blob", base + ":" + p)
        for p in paths
        if p.endswith(".py")
    }


if __name__ == "__main__":
    root = Path(sys.argv[1])
    public = []
    refs = {}
    for name in (
        ("requests", "flask", "werkzeug")
        if len(sys.argv) == 2
        else ("jinja", "build", "tox")
    ):
        case, refs[name] = select(root, name)
        public.append(case)
    (root / "cases.json").write_text(json.dumps(public))
    (root / "withheld.json").write_text(json.dumps(refs))
