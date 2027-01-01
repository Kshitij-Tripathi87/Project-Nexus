"""Separately signed historical comparison, with no candidate imports or eval."""

import ast
import sys
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from integration.p26.source import CASES, tree
from nexus.audit import parse
from nexus.canonical import digest, encode
from nexus.engineering import signed

FIX = {
    "packaging": "8cba45c9f372f2c285cd74c4e2b5b43c58979bd9",
    "click": "f85a35daa401b1aa2e9303e092890884fd11a890",
}
MODEL = "1d9614638d18024d0fbb36575a15f1302a3adf044df10345688ec4f6e1c4ff32"


def reference(root, repo):
    base, prefix, _ = CASES[repo]
    old = tree(root, repo, base, prefix)
    fixed = tree(root, repo, FIX[repo], prefix)
    if repo == "click":
        # Only Group command/group resolution and the group decorator. Keep the original
        # class guard (false-valued metaclasses must not be treated as absent).
        path = "src/click/decorators.py"
        boundary = "def argument("
        fixed[path] = (
            fixed[path].split(boundary, 1)[0]
            + boundary
            + old[path].split(boundary, 1)[1]
        )
        path = "src/click/core.py"
        fixed[path] = fixed[path].replace(
            "if self.command_class and ", "if self.command_class is not None and "
        )
    return old, {path: text for path, text in fixed.items() if text != old[path]}


def check(root, repo, scope, body, *, at=None):
    if (
        body["mode"] != "shadow"
        or body["scope"] != scope
        or body["model"] != MODEL
        or body["base"] != CASES[repo][0]
        or body["repo"] != repo
        or body["execution_allowed"] is not False
        or not 0 < body["expires"] - (time.time() if at is None else at) <= 300
    ):
        raise ValueError("scope mismatch")
    old, expected = reference(root, repo)
    if len(expected) != 2 or digest(old) != body["snapshot"]:
        raise ValueError("unexpected historical snapshot")
    changes = {}
    for edit in body["proposal"]["edits"]:
        path = edit["path"]
        row = edit["line"]
        if (
            path not in expected
            or type(row) != int
            or not 1 <= row <= len(old[path].splitlines())
            or row in changes.setdefault(path, {})
        ):
            raise ValueError("out of scope")
        if old[path].splitlines()[row - 1] != edit["before"]:
            raise ValueError("stale")
        changes[path][row] = edit["after"]
    checks = {}
    for path, text in expected.items():
        lines = old[path].split("\n")
        for row, value in changes.get(path, {}).items():
            lines[row - 1] = value
        candidate = "\n".join(lines)
        ast.parse(candidate)
        checks[path] = {
            "candidate": digest(candidate),
            "match": candidate == text,
            "base_match": old[path] == text,
        }
    ok = all(row["match"] for row in checks.values())
    if ok:
        reason = "Both files match the scoped historical contract."
    elif set(changes) != set(expected):
        reason = "A related module still has the defect."
    elif repo == "click":
        reason = "Default branch must run for a missing key or None, and must not run for an explicit class."
    else:
        reason = "Keep the caught exception as the cause of the wrapper."
    return {
        "outcome": "MATCH" if ok else "REVISE",
        "reason": reason,
        "checks": checks,
        "reference": FIX[repo],
    }


if __name__ == "__main__":
    path = Path(sys.argv[1])
    if len(sys.argv) == 2:
        key = Ed25519PrivateKey.generate()
        with path.open("xb") as f:
            f.write(key.private_bytes_raw())
        path.with_suffix(".pub").write_bytes(key.public_key().public_bytes_raw())
    else:
        root, repo, scope, pub = sys.argv[2:]
        doc = parse(sys.stdin.read())
        result = check(Path(root), repo, scope, signed(doc, bytes.fromhex(pub)))
        review = {**result, "proposal": digest(doc), "observed": int(time.time())}
        key = Ed25519PrivateKey.from_private_bytes(path.read_bytes())
        print(
            encode(
                {"body": review, "signature": key.sign(encode(review).encode()).hex()}
            )
        )
