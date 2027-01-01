"""Optional, public-snapshot mission projection. SQLite is worker-owned."""

import json
import os
import threading
from pathlib import Path

from workflo_worker_host.durable import Jobs

from integration.p27.grade import verify
from integration.p27.worker import submit, work
from nexus.canonical import digest
from nexus.engineering import scope_of

CASES = {
    case["repo"]: case
    for case in json.loads(
        Path(__file__).with_name("evidence").joinpath("cases.json").read_text()
    )
}


class Workspace:
    def __init__(self, home):
        self.queue = Jobs(home / "shadow.sqlite")
        self.root = Path(os.environ["P27_ROOT"]).resolve()
        self.cases = {}
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.loop, daemon=True)

    def register(self, config, mission, repo):
        self.cases[digest(scope_of(config, mission))] = CASES[repo]

    def start_history(self, config, mission, actor):
        scope = digest(scope_of(config, mission))
        if mission["revoked"] or scope not in self.cases:
            return False
        submit(self.queue, self.cases[scope], scope)
        return True

    def cancel_job(self, config, mission):
        scope = digest(scope_of(config, mission))
        return scope in self.cases and self.queue.cancel(scope)

    def loop(self):
        while not self.stop.wait(0.5):
            for scope in self.queue.pending():
                if self.stop.is_set():
                    return
                job = self.queue.read(scope)["job"]
                if (
                    scope not in self.cases
                    or job["case"] != self.cases[scope]
                    or job["mode"] != "shadow"
                ):
                    continue
                try:
                    work(self.queue, self.root, scope)
                except PermissionError:
                    continue

    def inspect(self, config, mission, decision=None):
        scope = digest(scope_of(config, mission))
        if mission["revoked"] or decision is not None or scope not in self.cases:
            return None
        case = self.cases[scope]
        job = self.queue.read(scope)
        state = {
            "profile": "diagnosis",
            "repo": case["repo"],
            "base": case["base"],
            "state": "idle",
            "execution_allowed": False,
            "external_inference": False,
        }
        if job:
            state.update(
                state=job["state"],
                generation=job["generation"],
                progress=job["progress"],
            )
            if job["receipt"]:
                body = verify(job["receipt"], scope)
                state.update(report=body, receipt=digest(job["receipt"]))
        return state
