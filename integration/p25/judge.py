"""Independent reference judge. Never import the model or repository code."""

import ast
import re
import sys
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from integration.p25.cases import CASES, inputs, sha
from nexus.audit import parse
from nexus.canonical import digest, encode
from nexus.engineering import signed

PIN = "1d9614638d18024d0fbb36575a15f1302a3adf044df10345688ec4f6e1c4ff32"


def check(body, root, mission, repo, now):
    commit, task, targets = CASES[repo]
    grant = body["grant"]
    if (
        body["purpose"] != "shadow.local-coder.v1"
        or body["repo"] != repo
        or body["mission"] != mission
        or body["commit"] != commit
        or grant["scope"] != mission + ":" + repo + ":" + commit
        or grant["mode"] != "shadow"
        or grant["model"] != PIN
        or grant["instruction"] != task
        or not now < grant["expires"] <= now + 240
        or body["execution_allowed"] is not False
        or body["external_inference"] is not False
        or set(body["edits"]) != set(targets)
        or set(grant["files"]) != set(targets)
    ):
        raise ValueError("scope or expiry")
    checks = 0
    for path, (lines, bad) in inputs(root, repo).items():
        edit = body["edits"][path]
        line, pin = targets[path]
        if (
            grant["files"][path] != sha(bad)
            or sha("\n".join(lines)) != edit["seed"]
            or not re.fullmatch("[a-z]+", edit["method"])
            or edit["line"] != bad.replace(".matches(", "." + edit["method"] + "(")
        ):
            raise ValueError("unexpected edit")
        lines[line - 1] = edit["line"]
        candidate = "\n".join(lines)
        if sha(candidate) != pin or edit["candidate"] != pin:
            raise ValueError("reference mismatch")
        calls = [
            node
            for node in ast.walk(ast.parse(candidate))
            if isinstance(node, ast.Call)
            and node.lineno == line
            and isinstance(node.func, ast.Attribute)
        ]
        if len(calls) != 1 or calls[0].func.attr != edit["method"]:
            raise ValueError("wrong call")
        marker = ast.literal_eval(calls[0].args[0])
        method = {"startswith": str.startswith, "endswith": str.endswith}[
            edit["method"]
        ]
        for value in (
            "",
            marker,
            marker + "x",
            "x" + marker,
            "x" + marker + "x",
            marker.upper(),
        ):
            expected = (
                value[: len(marker)] if repo == "click" else value[-len(marker) :]
            ) == marker
            if method(value, marker) != expected:
                raise ValueError("boundary regression")
            checks += 1
    return checks


if __name__ == "__main__":
    path = Path(sys.argv[1])
    if len(sys.argv) == 2:
        key = Ed25519PrivateKey.generate()
        with path.open("xb") as f:
            f.write(key.private_bytes_raw())
        path.with_suffix(".pub").write_bytes(key.public_key().public_bytes_raw())
    else:
        pub, root, mission, repo = sys.argv[2:]
        doc = parse(sys.stdin.read())
        body = signed(doc, bytes.fromhex(pub))
        now = int(time.time())
        checks = check(body, Path(root), mission, repo, now)
        key = Ed25519PrivateKey.from_private_bytes(path.read_bytes())
        review = {
            "purpose": "shadow.reference.v1",
            "proposal": digest(doc),
            "outcome": "REFERENCE_MATCH",
            "checks": checks,
            "observed": now,
        }
        print(
            encode(
                {"body": review, "signature": key.sign(encode(review).encode()).hex()}
            )
        )
