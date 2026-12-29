import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import ValidationError

from nexus import fixture
from nexus.api import build_api
from nexus.canonical import digest
from nexus.control import Conflict
from nexus.demo import Decision, Incident, shadow_evidence, verify


@pytest.mark.parametrize(
    "synthetic,mode,executor",
    [
        (False, "engine_shadow", object()),
        (True, "engine_shadow", None),
        (True, True, object()),
    ],
)
def test_executor_cannot_downgrade_or_mount_on_non_synthetic_api(
    synthetic, mode, executor
):
    signer = Ed25519PrivateKey.generate()
    config = SimpleNamespace(
        scope=None,
        policy=object(),
        dispatch_public_hex=signer.public_key().public_bytes_raw().hex(),
    )
    with pytest.raises(ValueError, match="isolated demo configuration"):
        build_api(
            None,
            config,
            (None,) * 4,
            signer,
            {},
            synthetic=synthetic,
            demo=mode,
            execution=executor,
        )


def test_development_evidence(monkeypatch):
    key = Ed25519PrivateKey.generate()
    m = {"id": uuid4(), "digest": digest(fixture.fixture("normal"))}
    report = fixture.check(m, key)
    assert verify(report, key.public_key())["qa"] == "pass"
    for field in ("mission", "plan", "qa", "isolation", "candidate"):
        with pytest.raises(Conflict):
            verify({**report, field: "replacement"}, key.public_key())
    with pytest.raises(Conflict):
        verify(report, Ed25519PrivateKey.generate().public_key())
    monkeypatch.setattr(fixture, "candidate", fixture.baseline)
    assert fixture.check(m, key)["qa"] == "fail"


def test_no_arbitrary_targets_or_bulk_grants():
    with pytest.raises(ValidationError):
        Incident(scenario="normal", target="external")
    for op in ("approve_all", "execute_sql", "deploy", "undo"):
        with pytest.raises(ValidationError):
            Decision(version=1, binding=digest("plan"), action=op)


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "pending",
        "attention",
        "revoked",
        "missing_preview",
        "wrong_mode",
        "failed",
        "reconcile",
        "altered",
    ],
)
def test_shadow_prerequisite(fault):
    observed = json.loads(
        Path(__file__).with_name("observation.sample.json").read_bytes()
    )
    hr = observed["handrail"]
    hr["preview_digest"] = "b" * 64
    if fault == "missing_preview":
        hr.pop("preview_digest")
    if fault == "wrong_mode":
        hr["mode"] = "live"
    if fault == "failed":
        observed["workflo"]["status"] = "failed"
    if fault == "reconcile":
        hr["reconciliation_required"] = True
    task = {
        "state": "queued" if fault == "pending" else "observed",
        "attention": fault == "attention",
        "revoked": fault == "revoked",
        "result": observed,
        "events": [
            {
                "kind": "observation_recorded",
                "detail": json.dumps({"result_digest": digest(observed)}),
            }
        ],
    }
    if fault == "altered":
        hr["preview_digest"] = "a" * 64
    if fault == "none":
        assert shadow_evidence(task)["verdict"] == "unverified"
    else:
        with pytest.raises(Conflict):
            shadow_evidence(task)
