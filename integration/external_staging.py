"""Verify a private, published AWS Lambda from provider readback and invocation records.

The acquisition channel is an authenticated AWS caller. This verifier checks evidence
consistency and the exact package; it does not claim that the JSON is AWS-signed.
"""

import base64
import hashlib
import json
from datetime import datetime
from pathlib import Path

from integration.lambda_package import package
from integration.tier_stage import FIX
from nexus.audit import parse

CASES = [
    ({"op": "health"}, {"status": "ok", "service": "support-tier"}),
    ({"plan": "pro", "state": "active"}, {"support_tier": "priority"}),
    ({"plan": "enterprise", "state": "active"}, {"support_tier": "priority"}),
    *[
        ({"plan": p, "state": s}, {"support_tier": "standard"})
        for p, s in [
            ("free", "active"),
            ("pro", "trial"),
            ("pro", "cancelled"),
            ("enterprise", "cancelled"),
            ("enterprise", "trial"),
        ]
    ],
    ({"plan": "unknown", "state": "active"}, {"error": "invalid_subscription"}),
]


def verify(folder: Path, *, now: int | None = None):
    report = folder / "p14-external.json"
    artifact = folder / "p14-observed.zip"
    if report.stat().st_size > 100_000 or artifact.stat().st_size > 100_000:
        raise ValueError("Oversized staging evidence")
    data = parse(report.read_text())
    c = data["config"]
    name = c["FunctionArn"].split(":")[-2]
    version = c["Version"]
    raw = artifact.read_bytes()
    code = hashlib.sha256(raw)
    observed = int(datetime.fromisoformat(data["observed"]).timestamp())
    if (
        raw != package()
        or base64.b64decode(c["CodeSha256"], validate=True) != code.digest()
        or not c["FunctionArn"].startswith("arn:aws:lambda:ap-south-1:")
        or not name.startswith("nexus-p14-staging-")
        or version != c["FunctionArn"].split(":")[-1]
        or not version.isdecimal()
        or version == "0"
        or c["State"] != "Active"
        or c["Handler"] != "lambda_entry.handler"
        or c["Runtime"] != "python3.12"
        or c["Environment"]
        or c["Layers"]
        or c["VpcConfig"]
        or data["security"]
        != {
            "attached": [],
            "inline": [],
            "version_policy_absent": True,
            "function_url_absent": True,
            "event_sources": [],
        }
        or len(data["observations"]) != len(CASES)
        or (now is not None and not 0 <= now - observed <= 900)
    ):
        raise ValueError("Unexpected package, stage identity or security configuration")
    for row, (event, expected) in zip(data["observations"], CASES, strict=True):
        if "error" not in expected:
            expected = {**expected, "digest": "sha256:" + FIX, "version": version}
        if (
            row["event"] != event
            or row["status"] != 200
            or row["error"] is not None
            or row["version"] != version
            or json.loads(row["payload"]) != expected
        ):
            raise ValueError("Published version failed independent invocation")
    return {
        "function": name,
        "version": version,
        "region": "ap-south-1",
        "package_digest": code.hexdigest(),
        "report_digest": hashlib.sha256(report.read_bytes()).hexdigest(),
        "observed_at": observed,
        "checks": len(CASES),
    }
