"""Synthetic mission sidecar. Never contributes to delivery, execution or approval."""

import time
from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from nexus.audit import parse
from nexus.canonical import digest, encode

GENERATOR = "31fcdcb5d6694de21717267c967be0242a8dee44bbf3c6d140fb3e2aab17d040"
ORIGINAL = "28c83587771566a8b5510c8d80d98cc950a9dd6a58446ab7a664108589383c8f"
CANDIDATE = "791c2cecaa97853bbb19d5b7ba9d577598abbfccf0b571b946e1b06d343d810f"
ARTIFACT = "8052cc2b9bbe6342ecbb30e7efd1f1ee3739cf9384b545b53df9125a32924989"
SUITE = "dc94e71a438594205621ea987690ca327c1ca16fdb630b53e90d26bbbae2cbfd"


def scope_of(config, mission):
    s = config.scope
    return {
        "tenant": str(s.tenant),
        "workspace": str(s.workspace),
        "project": str(s.project),
        "environment": str(s.environment),
        "binding": str(config.binding_id),
        "mission": str(mission["id"]),
        "plan": mission["digest"],
    }


@dataclass(frozen=True)
class ProofStore:
    directory: Path
    worker: bytes
    reviewer: bytes

    def project(self, config, mission):
        blocked = {"state": "unavailable", "execution_allowed": False}
        path = self.directory / (str(mission["id"]) + ".json")
        if not path.exists():
            return None
        if (
            self.worker == self.reviewer
            or mission["revoked"]
            or not config.enabled
            or mission["state"] == "cancelled"
        ):
            return blocked
        try:
            with path.open("rb") as f:
                data = f.read(16385)
            if len(data) > 16384:
                return blocked
            obj = parse(data.decode())

            def signed(name, key):
                doc = obj[name]
                Ed25519PublicKey.from_public_bytes(key).verify(
                    bytes.fromhex(doc["signature"]), encode(doc["body"]).encode()
                )
                return doc["body"]

            change = signed("change", self.worker)
            qa = signed("qa", self.reviewer)
            start, end = change["issued"], change["expires"]
            if any(type(n) is not int for n in (start, end, qa["issued"])):
                return blocked
            if change != {
                "purpose": "shadow.proposal.v1",
                "scope": scope_of(config, mission),
                "original": ORIGINAL,
                "generator": GENERATOR,
                "candidate": CANDIDATE,
                "artifact": ARTIFACT,
                "issued": start,
                "expires": end,
            }:
                return blocked
            if qa != {
                "purpose": "shadow.replay.v1",
                "change": digest(obj["change"]),
                "artifact": ARTIFACT,
                "suite": SUITE,
                "failed": "test_active_pro",
                "passed": 8,
                "issued": qa["issued"],
                "reports": digest(obj["reports"]),
            }:
                return blocked
            from nexus.tier_reports import check

            for label in ("before", "after"):
                check(obj["reports"][label].encode(), original=label == "before")
            if (
                not start
                <= qa["issued"]
                <= time.time()
                < end
                <= min(start + 900, mission["expires"].timestamp())
            ):
                return {**blocked, "state": "expired"}
            return {
                "state": "rehearsed",
                "original": ORIGINAL,
                "candidate": CANDIDATE,
                "artifact": ARTIFACT,
                "suite": SUITE,
                "review": digest(obj["qa"]),
                "expires": end,
                "execution_allowed": False,
            }
        except (
            OSError,
            KeyError,
            ValueError,
            InvalidSignature,
            TypeError,
            AttributeError,
            RecursionError,
        ):
            return blocked
