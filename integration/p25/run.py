"""Run a local, shadow-only multi-file repair and independent reference evaluation."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from workflo_worker_host.local_coder import MODEL, propose

from integration.p25.cases import CASES, inputs, sha
from nexus.canonical import digest, encode
from nexus.engineering import signed


def seal(body, key):
    return {"body": body, "signature": key.sign(encode(body).encode()).hex()}


def generate(root, runtime, weights, repo, mission):
    commit, instruction, targets = CASES[repo]
    rows = inputs(root, repo)
    lines = {p: b for p, (_, b) in rows.items()}
    scope = mission + ":" + repo + ":" + commit
    grant = {
        "scope": scope,
        "mode": "shadow",
        "model": MODEL,
        "instruction": instruction,
        "expires": int(time.time()) + 180,
        "files": {p: sha(b) for p, b in lines.items()},
    }
    edits = propose(runtime, weights, scope, grant, lines)
    for path, item in edits.items():
        parts, _bad = rows[path]
        item["seed"] = sha("\n".join(parts))
        parts[targets[path][0] - 1] = item["line"]
        item["candidate"] = sha("\n".join(parts))
    return {
        "purpose": "shadow.local-coder.v1",
        "mission": mission,
        "repo": repo,
        "commit": commit,
        "grant": grant,
        "edits": edits,
        "execution_allowed": False,
        "external_inference": False,
    }


def main():
    parser = argparse.ArgumentParser()
    for name in ("root", "runtime", "weights", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--shadow", required=True, action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    args.out.mkdir(mode=0o700)
    author = Ed25519PrivateKey.generate()
    pub = author.public_key().public_bytes_raw().hex()
    mission = uuid.uuid4().hex
    with tempfile.TemporaryDirectory() as private:
        key = Path(private) / "qa"
        subprocess.run(
            [sys.executable, "-m", "integration.p25.judge", str(key)], check=True
        )
        qa = Path(private, "qa.pub").read_bytes()
        if pub == qa.hex():
            raise ValueError("same signer")
        for repo in CASES:
            report = generate(args.root, args.runtime, args.weights, repo, mission)
            doc = seal(report, author)
            print(repo, encode(report["edits"]), flush=True)
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "integration.p25.judge",
                    str(key),
                    pub,
                    str(args.root.absolute()),
                    mission,
                    repo,
                ],
                check=False,
                input=encode(doc),
                text=True,
                capture_output=True,
                timeout=20,
            )
            if result.returncode:
                raise ValueError(result.stderr)
            verdict = json.loads(result.stdout)
            verified = signed(verdict, qa)
            if (
                verified["proposal"] != digest(doc)
                or verified["outcome"] != "REFERENCE_MATCH"
            ):
                raise ValueError("unbound QA")
            bundle = {"proposal": doc, "review": verdict, "author": pub, "qa": qa.hex()}
            (args.out / (repo + ".json")).write_text(encode(bundle) + "\n")
            print(
                repo,
                verified["outcome"],
                verified["checks"],
                digest(bundle),
                flush=True,
            )


if __name__ == "__main__":
    main()
