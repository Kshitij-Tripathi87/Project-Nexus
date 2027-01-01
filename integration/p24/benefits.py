"""Local neural proposal for the fixed synthetic shipping and refund incident."""

import re

from workflo_worker_host.edit_gateway import EditPermission, propose
from workflo_worker_host.neural_edit import MODEL, decode, retrieve
from workflo_worker_host.repair_lab import snapshot

from integration.p23.workspace import Workspace
from integration.p24.oracle import PINS, sha


def matches(index, query):
    best = {}
    for clause in query.lower().split(" and "):
        if clause.strip():
            for hit in retrieve(index, clause):
                if hit["score"] > best.get(hit["path"], {}).get("score", 0):
                    best[hit["path"]] = hit
    return sorted(best.values(), key=lambda h: -h["score"])


class Benefits(Workspace):
    intent = "Plus members pay shipping and lose refund credit"
    profile = "synthetic/benefits"

    def instruction(self, note):
        # The decoder uses unordered features. Check direction and scope first.
        if not re.fullmatch(
            r"(?:please )?(?:(?:check|evaluate|test|put) )?(?:the )?"
            r"(?:location|destination|region|country|geography|zone|address) "
            r"(?:first|before (?:the )?(?:subscription tier|plan|membership|subscription|tier|account|package))"
            r"(?: (?:in|for) both (?:rules|files|modules))?[.!]?",
            note.strip().lower(),
        ):
            return None
        try:
            tokens, _ = decode(note)
        except ValueError:
            return None
        return note if tokens[3] == "B" else None

    def examine(self, key, job):
        scope = job["scope"]
        root = scope.get("root", key)
        if self.gateway.scope != root:
            raise PermissionError("model disabled")
        self.record(root, key, "Planner", "Limit changes to the two benefit rules")
        files = snapshot(self.repo, self.commit, self.profile)
        if {k: sha(v) for k, v in files.items()} != PINS:
            raise ValueError("unknown Git snapshot")
        index = {
            path: {
                "symbols": [
                    line[4:].split("(")[0]
                    for line in text.splitlines()
                    if line.startswith("def ")
                ]
            }
            for path, text in files.items()
        }
        hits = matches(index, self.intent)
        paths = tuple(row["path"] for row in hits)
        if set(paths) != {"fees.py", "credits.py"}:
            raise ValueError("retrieval mismatch")
        self.record(root, key, "Retrieval", "Matched two modules · cosine similarity")
        permit = EditPermission(key, MODEL, job["expires"], paths, "plus")
        self.record(root, key, "Model gateway", "Local decoder · scoped grant")
        result = propose(
            permit,
            key,
            {p: files[p] for p in paths},
            scope.get("instruction", "Include Plus and check the plan first"),
        )
        for c in result["changes"]:
            self.record(
                root, key, "Patch author", c["file"] + " · " + c["candidate"][:10]
            )
        self.record(root, key, "Critic", "Two scoped return expressions")
        self.record(root, key, "QA", "Submitted both modules as one proposal")
        return {
            **result,
            "commit": self.commit,
            "root": self.profile,
            "sources": files,
            "context": hits,
            "ranking": list(paths),
            "index": index,
            "references": [
                {
                    "caller": "checkout.py",
                    "line": 6,
                    "definition": p,
                    "symbol": index[p]["symbols"][0],
                }
                for p in paths
            ],
            "execution_allowed": False,
            "external_inference": False,
        }

    def find(self, config, mission, query):
        report = (self.inspect(config, mission) or {}).get("report")
        return matches(report["index"], query) if report else []
