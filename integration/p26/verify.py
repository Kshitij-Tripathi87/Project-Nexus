"""Replay static receipts using pinned pre-fix and reference trees."""

import sys
from pathlib import Path

from integration.p26.judge import check
from integration.p26.source import CASES
from nexus.audit import parse
from nexus.canonical import digest
from nexus.engineering import signed


def verify(root, directory):
    completed = set()
    for folder in directory.iterdir():
        if not folder.is_dir() or len(folder.name) != 64:
            continue
        parent = None
        keys = None
        passed = False
        scope = "sha256:" + folder.name
        for index, path in enumerate(sorted(folder.glob("*.json")), 1):
            bundle = parse(path.read_text())
            pair = (bundle["author"], bundle["qa"])
            if passed or index > 3 or pair[0] == pair[1] or (keys and keys != pair):
                raise ValueError("invalid custody or continuation")
            keys = pair
            body = signed(bundle["proposal"], bytes.fromhex(pair[0]))
            review = signed(bundle["review"], bytes.fromhex(pair[1]))
            if (
                body["iteration"] != index
                or body["parent"] != parent
                or review["proposal"] != digest(bundle["proposal"])
            ):
                raise ValueError("chain broken")
            repo = body["repo"]
            expected = check(root, repo, scope, body, at=review["observed"])
            if any(review[k] != v for k, v in expected.items()):
                raise ValueError("QA mismatch")
            parent = digest(bundle)
            print(repo, index, expected["outcome"], parent)
            passed = expected["outcome"] == "MATCH"
            if passed:
                if repo in completed:
                    raise ValueError("duplicate case")
                completed.add(repo)
        if not passed:
            raise ValueError("unfinished case")
    if completed != set(CASES):
        raise ValueError("missing case")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
