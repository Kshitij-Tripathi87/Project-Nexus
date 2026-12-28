import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nexus.audit import parse, seal, verify


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "expired",
        "future",
        "wrong_key",
        "tenant",
        "mission",
        "edit",
        "truncate",
        "reference",
        "gap",
        "stale",
        "duplicate",
    ],
)
def test_export(fault):
    key = Ed25519PrivateKey.generate()
    tenant, mid = uuid4(), uuid4()
    issued = datetime.now(UTC) - timedelta(seconds=1)
    issued += timedelta(days={"expired": -2, "future": 1}.get(fault, 0))
    data = {
        "issued_at": issued.isoformat(),
        "expires_at": (issued + timedelta(days=1)).isoformat(),
        "tenant_id": str(tenant),
        "mission_id": str(mid),
        "version": 2,
        "aggregate_verdict": "unverified",
        "timeline": [{"sequence": 1}, {"sequence": 2}],
        "references": [{"engine": "workflo", "digest": "sha256:" + "a" * 64}],
    }
    if fault == "gap":
        data["timeline"][1]["sequence"] = 3
    doc = seal(data, "local", key)
    if fault == "wrong_key":
        key = Ed25519PrivateKey.generate()
    if fault == "tenant":
        tenant = uuid4()
    if fault == "mission":
        mid = uuid4()
    if fault == "edit":
        data["aggregate_verdict"] = "verified"
    if fault == "truncate":
        data["timeline"].pop()
    if fault == "reference":
        data["references"].clear()
    raw = json.dumps(doc)
    if fault == "duplicate":
        raw = '{"signature":"x",' + raw[1:]

    def check():
        return verify(
            parse(raw), key.public_key(), tenant, mid, 3 if fault == "stale" else 2
        )

    if fault == "none":
        assert check() == doc["digest"]
    else:
        with pytest.raises(ValueError):
            check()
