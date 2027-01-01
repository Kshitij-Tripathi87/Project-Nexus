"""Trusted local scheduling adapter. A lease is not permission to execute a repair."""

import asyncio
import sqlite3
import time

from workflo_worker_host.shadow_queue import Queue

from integration.p20.run import open_store, run
from nexus.canonical import digest
from nexus.engineering import BLOCKED, scope_of


class Session:
    def __init__(self, home, worker):
        self.home, self.worker = home, worker
        self.queue = Queue(home / "plans.sqlite")

    def enqueue(self, config, mission):
        key = digest(scope_of(config, mission))
        if not config.enabled or mission["revoked"] or mission["state"] == "cancelled":
            self.queue.cancel(key)
            raise PermissionError("withdrawn mission")
        self.queue.enqueue(key, int(mission["expires"].timestamp() * 1000))
        return key

    def process(self, config, mission):
        key = self.enqueue(config, mission)
        if self.queue.status(key)["state"] == "complete":
            if self.project(config, mission).get("state") != "rehearsed":
                raise PermissionError("receipt unavailable")
            return open_store(self.home)
        generation = self.queue.claim(key)
        store = run(self.home, self.worker, config, mission, multi=True)
        proof = store.project(config, mission)
        if (
            not proof
            or not proof.get("investigation")
            or proof["expires"] <= time.time()
        ):
            raise PermissionError("unverified job output")
        self.queue.finish(key, generation, proof["review"])
        return store

    async def attach(self, config, mission):
        return await asyncio.to_thread(self.process, config, mission)

    def project(self, config, mission):
        try:
            key = digest(scope_of(config, mission))
            state = self.queue.status(key)
            if not state or state["state"] != "complete":
                return BLOCKED.copy()
            proof = open_store(self.home).project(config, mission)
            if (
                not proof
                or not proof.get("investigation")
                or proof["review"] != state["receipt"]
            ):
                return BLOCKED.copy()
            return {**proof, "job": {**state, "id": key}}
        except (sqlite3.Error, OSError, ValueError):
            return BLOCKED.copy()
