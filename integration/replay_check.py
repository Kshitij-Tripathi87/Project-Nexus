"""Exercise signed KMS receipt ordering across independent processes."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from nexus.stage_guard import validate
from nexus.stage_sequence import accept, initialize


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--consume", type=int, choices=[1, 2])
    p.add_argument("--db", type=Path)
    args = p.parse_args()
    root = args.folder
    if args.consume:
        receipt = json.loads((root / f"receipt{args.consume}").read_text())
        guard = validate(
            receipt,
            (root / "trust.json").read_text().strip(),
            (root / "challenge").read_text().strip(),
            receipt["observed"],
            [],
        )
        if guard["state"] != "matched":
            raise ValueError("Expected a signed match")
        try:
            accept(args.db, receipt)
        except ValueError as e:
            print(str(e))
            return 9
        print("Accepted", receipt["sequence"])
        return 0
    with tempfile.TemporaryDirectory() as temp:
        db = Path(temp) / "ledger"
        initialize(db)
        for sample, expected in [(1, 0), (2, 0), (2, 0), (1, 9)]:
            r = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "integration.replay_check",
                    str(root),
                    "--db",
                    str(db),
                    "--consume",
                    str(sample),
                ],
                check=False,
            )
            if r.returncode != expected:
                raise RuntimeError("Unexpected persistence result")
    return 0


if __name__ == "__main__":
    sys.exit(main())
