"""Paired P28/P29 retrieval comparison. No inference and no reference input."""

import json
import sys
from pathlib import Path

from workflo_worker_host.retrieve import retrieve
from workflo_worker_host.symbol_repair import build

from integration.p27.prepare import snapshot
from nexus.canonical import digest, encode


def run(root, out):
    cases = json.loads((root / "cases.json").read_text())
    with out.open("x") as f:
        for case in cases:
            files = snapshot(root, case)
            row = {"id": case["id"], "snapshot": digest(files)}
            for name, fn in (("p28", retrieve), ("p29", build)):
                try:
                    result = fn(files, case["ticket"])
                    row[name] = [
                        {k: d[k] for k in ("path", "start", "end")}
                        for d in result["pool"]
                    ]
                except Exception as exc:  # noqa: BLE001
                    row[name] = []
                    row[name + "_error"] = type(exc).__name__
            f.write(encode(row) + "\n")
            f.flush()
    print(f"sealed {len(cases)} paired retrieval comparisons; no reference input")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
