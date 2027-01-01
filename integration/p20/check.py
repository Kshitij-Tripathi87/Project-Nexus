"""Offline integrity read. The trust directory and requested scope come from the operator."""

import json
import sys
from pathlib import Path

from integration.p20.run import open_store
from nexus.engineering import read, verify

if __name__ == "__main__":
    store = open_store(Path(sys.argv[1]))
    scope = json.load(sys.stdin)
    change, trace = verify(
        read(store.path(scope) / "bundle.json"), scope, store.worker, store.qa
    )
    print(
        json.dumps(
            {
                "artifact": change["artifact"],
                "events": len(trace),
                "execution_allowed": False,
                "historical_only": True,
            }
        )
    )
