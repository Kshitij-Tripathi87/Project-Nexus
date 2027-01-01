"""P20 shadow proof reader. Private signing keys are not required by the API."""

import difflib
import time
from hashlib import sha256
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from nexus.audit import parse
from nexus.canonical import digest, encode
from nexus.proposal import ARTIFACT, CANDIDATE, ORIGINAL, SUITE, scope_of
from nexus.tier_reports import check

ENGINE = "4fe22a9dc76575bd3318c1ce407cdc1ee8822e5e6765e3c32d710b3d5aeb8ab4"
PLANNER = "7a6e9f3ce19563c5824549ce8441dba4579050c515adad2b02733c7b1e3ecd02"
ADAPTER = "16bb8a7adae50ecb5d2d57883286ab94e08e92eb6a1f1c2a9b127d11341caf99"
BLOCKED = {"state": "unavailable", "execution_allowed": False}
QA_STEPS = ["baseline", "regression", "matrix", "attest"]


def read(path):
    with path.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("oversize evidence")
    return parse(raw.decode())


def signed(doc, key):
    if set(doc) != {"body", "signature"}:
        raise ValueError("unexpected envelope")
    Ed25519PublicKey.from_public_bytes(key).verify(
        bytes.fromhex(doc["signature"]), encode(doc["body"]).encode()
    )
    return doc["body"]


def inspect_change(doc, key, scope):
    body = signed(doc, key)
    if (
        body["scope"] != scope
        or body["purpose"]
        != (
            "workflo.proposal.p21"
            if "investigation" in body
            else "workflo.proposal.p20"
        )
        or body["engine"] != ENGINE
    ):
        raise ValueError("incorrect binding")
    if body["file"] != "tier.py" or body["artifact"] != ARTIFACT:
        raise ValueError("incorrect artifact")
    for k, pin in (("original", ORIGINAL), ("source", CANDIDATE)):
        if sha256(body[k].encode()).hexdigest() != pin:
            raise ValueError("unapproved source")
    if "investigation" in body:
        expected = {
            "planner": PLANNER,
            "permissions": ["inspect", "plan"],
            "files": {"tier.py": ORIGINAL, "lambda_entry.py": ADAPTER},
            "references": [
                {
                    "caller": "lambda_entry.py",
                    "line": 18,
                    "definition": "tier.py",
                    "symbol": "route",
                }
            ],
        }
        if body["investigation"] != expected or [
            e["detail"] for e in body["trace"] if e["tool"] == "inspect"
        ] != sorted(expected["files"]):
            raise ValueError("unexpected dependency graph")
    trace = body["trace"]
    if (
        not 3 <= len(trace) <= 32
        or trace[-1]["tool"] != "propose"
        or any(
            x["seq"] != i
            or x["tool"] not in ("inspect", "diagnose", "evaluate", "propose")
            for i, x in enumerate(trace, 1)
        )
    ):
        raise ValueError("bad trace")
    return body


def verify(bundle, scope, worker, qa):
    if worker == qa:
        raise ValueError("separate QA required")
    change = inspect_change(bundle["change"], worker, scope)
    checkup = signed(bundle["qa"], qa)
    multi = "investigation" in change
    if multi:
        expected = {}
        for phase in ("before", "after"):
            values = {"free/unknown": 400, "unknown/active": 400}
            for plan in ("pro", "free", "enterprise"):
                for state in ("active", "trial", "cancelled"):
                    priority = state == "active" and (
                        plan == "enterprise" or (phase == "after" and plan == "pro")
                    )
                    values[plan + "/" + state] = "priority" if priority else "standard"
            expected[phase] = values
        if checkup["paired"] != expected:
            raise ValueError("unexpected QA matrix")
    if (
        checkup["purpose"] != ("nexus.qa.p21" if multi else "nexus.qa.p20")
        or checkup["proposal"] != digest(bundle["change"])
        or checkup["artifact"] != ARTIFACT
        or checkup["suite"] != SUITE
    ):
        raise ValueError("QA linkage failed")
    for label in ("before", "after"):
        check(checkup[label].encode(), original=label == "before")
    if checkup["matrix"] != 11 or [e["tool"] for e in checkup["trace"]] != QA_STEPS:
        raise ValueError("incomplete QA")
    events = change["trace"] + checkup["trace"]
    times = [change["issued"], *[e["at"] for e in events], change["expires"]]
    if (
        not all(type(t) is int for t in times)
        or sorted(times) != times
        or not 0 < times[-1] - times[0] <= 900000
        or times[-2] > time.time_ns() // 1000000
    ):
        raise ValueError("inconsistent proof clock")
    return change, events


class Evidence:
    def __init__(self, directory: Path, worker: bytes, qa: bytes):
        self.directory, self.worker, self.qa = directory, worker, qa

    def path(self, scope):
        return self.directory / digest(scope).split(":")[1]

    def project(self, config, mission):
        scope = scope_of(config, mission)
        path = self.path(scope) / "bundle.json"
        if not path.exists():
            return None
        if mission["revoked"] or mission["state"] == "cancelled" or not config.enabled:
            return BLOCKED.copy()
        try:
            bundle = read(path)
            body, trace = verify(bundle, scope, self.worker, self.qa)
            expires = body["expires"] / 1000
            if time.time() >= expires or expires > mission["expires"].timestamp():
                return {**BLOCKED, "state": "expired"}
            old, new = body["original"].splitlines(), body["source"].splitlines()
            lines = []
            for tag, a, b, c, d in difflib.SequenceMatcher(
                None, old, new, autojunk=False
            ).get_opcodes():
                if tag in ("delete", "replace"):
                    lines.extend(["-", i + 1, None, old[i]] for i in range(a, b))
                if tag in ("insert", "replace"):
                    lines.extend(["+", None, i + 1, new[i]] for i in range(c, d))
                if tag == "equal":
                    lines.extend(
                        [" ", i + 1, c + i - a + 1, old[i]] for i in range(a, b)
                    )
            return {
                **(
                    {
                        "paired": bundle["qa"]["body"]["paired"],
                        "investigation": body["investigation"],
                        "proposal": digest(bundle["change"]),
                    }
                    if "investigation" in body
                    else {}
                ),
                "state": "rehearsed",
                "execution_allowed": False,
                "original": ORIGINAL,
                "candidate": CANDIDATE,
                "artifact": ARTIFACT,
                "suite": SUITE,
                "review": digest(bundle["qa"]),
                "expires": expires,
                "lines": lines,
                "trace": trace,
                "file": body["file"],
                "matrix": bundle["qa"]["body"]["matrix"],
            }
        except (
            OSError,
            KeyError,
            InvalidSignature,
            TypeError,
            ValueError,
            AttributeError,
            IndexError,
            RecursionError,
        ):
            return BLOCKED.copy()
