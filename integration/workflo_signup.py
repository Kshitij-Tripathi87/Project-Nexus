"""Fixed-source development run. No caller-supplied checkout, commands or environment."""

import inspect
import json
import os
import sys
import tempfile
from pathlib import Path

from nexus.canonical import digest
from nexus.fixture import baseline, candidate

TEST = """from pathlib import Path
from signup import signup

def test_paid():
    actual = signup(True)
    Path("paid.txt").write_text(actual)
    assert actual == "priority"

def test_free():
    actual = signup(False)
    Path("free.txt").write_text(actual)
    assert actual == "standard"
"""


def module_source(fn):
    return inspect.getsource(fn) + "\nsignup = " + fn.__name__ + "\n"


def plan_inputs():
    return {
        "baseline": digest(module_source(baseline)),
        "candidate": digest(module_source(candidate)),
        "tests": digest(TEST),
        "executor": "workflo_worker.execute_run",
        "target": "Handrail disposable SQLite staging",
        "policy": "handrail.individual.v1",
    }


def run(fn):
    from workflo_worker.executor import execute_run

    class LocalLog:
        def log(self, line):
            pass

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = module_source(fn)
        (root / "signup.py").write_bytes(source.encode())
        (root / "test_signup.py").write_bytes(TEST.encode())
        os.environ.update(
            WORKFLO_REPO_PATH=tmp,
            PROBE_GROUPS='["surface"]',
            PIP_NO_INDEX="1",
            PIP_DISABLE_PIP_VERSION_CHECK="1",
            PIP_TARGET=str(root / "deps"),
        )
        summary = execute_run(
            {"goal": "regression", "config": {"timeout_seconds": 10}}, LocalLog()
        )
        if (
            summary.collection_error
            or summary.pytest_timed_out
            or summary.total != 2
            or summary.skipped
        ):
            raise RuntimeError("Workflo collection failed")
        return {
            "source": digest(source),
            "tests": digest(TEST),
            "passed": summary.passed,
            "failed": summary.failed,
            "exit": summary.pytest_exit_code,
            "summary_digest": digest(summary.model_dump(mode="json")),
            "cases": [
                {
                    "paid": paid,
                    "expected": expected,
                    "actual": (root / name).read_text(),
                }
                for paid, expected, name in [
                    (True, "priority", "paid.txt"),
                    (False, "standard", "free.txt"),
                ]
            ],
        }


if __name__ == "__main__":

    def offline(event, args):
        if event in ("socket.getaddrinfo", "socket.connect"):
            raise PermissionError("Local development worker has no network grant")

    sys.addaudithook(offline)
    print(json.dumps([run(baseline), run(candidate)]))
