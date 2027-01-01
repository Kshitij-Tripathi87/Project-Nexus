"""Verify preserved P16 inputs from the root of the release checkout."""

import hashlib
import json
import subprocess
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[2]
    pins = json.loads(Path(__file__).with_name("baseline.json").read_text())

    def git(path, *args):
        return subprocess.check_output(
            ["git", "-C", str(path), *args], text=True
        ).strip()

    prior = None
    for pr in pins["stack"]:
        if prior and pr["base"] != prior:
            raise ValueError("PR ordering changed")
        prior = pr["source"]
        git(root, "merge-base", "--is-ancestor", prior, "HEAD")
    if git(root, "rev-parse", prior + "^{tree}") != pins["tree"]:
        raise ValueError("Baseline tree mismatch")
    for file, expected in pins["sha256"].items():
        if hashlib.sha256((root / file).read_bytes()).hexdigest() != expected:
            raise ValueError("Changed evidence " + file)
    for engine, sha in pins["engines"].items():
        path = root / ".engines" / engine
        if git(path, "rev-parse", "HEAD") != sha:
            raise ValueError("Engine revision mismatch")
        if engine == "workflo":
            git(
                path,
                "apply",
                "--reverse",
                "--check",
                str(root / "integration/workflo.patch"),
            )
            diff = subprocess.check_output(["git", "-C", str(path), "diff", "HEAD"])
            if hashlib.sha256(diff).hexdigest() != pins["workflo_diff"]:
                raise ValueError("Unrecognized Workflo modifications")
        elif git(path, "status", "--porcelain"):
            raise ValueError("Handrail tree changed")
    print("P16 archive, engine revisions and tracked changes matched")


if __name__ == "__main__":
    main()
