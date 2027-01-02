"""Golden decisions are ordered by the safest next human task."""

import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from integration.delivery_fixture import Fixture
from nexus.assessment import decide, project
from nexus.control import Scope
from nexus.delivery import source_pin


@pytest.mark.parametrize(
    "change,first,action",
    [
        ({}, "candidate_unlinked", "propose_candidate"),
        ({"eligible": False}, "source_scope_missing", "inspect_plan"),
        ({"relationship": "proposed"}, "candidate_proposed", "review_candidate"),
        ({"relationship": "reviewed"}, "plan_pending", "review_plan"),
        (
            {"relationship": "invalidated", "comparison": "stale_observation"},
            "stale_observation",
            "refresh_delivery",
        ),
        ({"partial": True}, "needs_human", "reconcile"),
        ({"incident": {"resolved": False}}, "open_incident", "inspect_incident"),
        ({"expired": True}, "plan_expired", "replan"),
        (
            {
                "state": "observed",
                "relationship": "reviewed",
                "incident": {"resolved": True},
            },
            "feedback_pending",
            "review_preview",
        ),
        (
            {
                "state": "observed",
                "relationship": "reviewed",
                "preview": "stale",
                "feedback": True,
            },
            "stale_preview",
            "refresh_preview",
        ),
        (
            {"state": "observed", "relationship": "reviewed", "feedback": True},
            "independent_qa_missing",
            "inspect_qa_gap",
        ),
    ],
)
def test_golden_decisions(change, first, action):
    facts = {
        "state": "awaiting_plan",
        "relationship": "unlinked",
        "comparison": "matched",
        "incident": None,
        "expired": False,
        "preview": "current",
        "feedback": False,
    }
    result = decide(**(facts | change))
    assert result["blockers"][0] == first
    assert result["next_action"] == action
    assert result["aggregate_verdict"] == "unverified"
    assert result["authority"] == "shadow_only" and not result["execution_allowed"]


def test_expiry_without_mission_change(monkeypatch):
    cfg = SimpleNamespace(
        scope=Scope(*(uuid4() for _ in range(4))),
        binding_id=uuid4(),
        policy=None,
        github=Fixture(monkeypatch).source,
    )
    now = datetime(2026, 12, 31, tzinfo=UTC)
    delivery = {
        "finding": "matched",
        "config_digest": source_pin(cfg),
        "runtime": {"timestamp": int(now.timestamp())},
    }
    row = {
        "id": uuid4(),
        "version": 1,
        "revision": 1,
        "state": "awaiting_plan",
        "digest": "p",
        "body": '{"profile":"observe.v1"}',
        "plan_digest": "p",
        "mission_version": 1,
        "delivery": json.dumps(delivery),
        "delivery_id": uuid4(),
        "evaluated": now,
        "observed_at": now,
        "expires_at": now + timedelta(hours=1),
        "candidate": None,
        "result": None,
        "feedback": None,
        "incident": None,
        "failed_at": None,
    }
    fresh = project(cfg, row)
    stale = project(cfg, dict(row, evaluated=now + timedelta(seconds=300)))
    assert (
        fresh["identity"] == stale["identity"]
        and fresh["facts_digest"] != stale["facts_digest"]
    )
    assert (
        fresh["comparison"] == "matched" and stale["comparison"] == "stale_observation"
    )


def test_independent_report_and_deployment_identity():
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from nexus.canonical import encode
    from nexus.delivery import (
        GitHubSource,
        Inspection,
        deployment_status,
        verify_regression,
    )

    key = Ed25519PrivateKey.generate()
    issuer = key.public_key().public_bytes_raw().hex()
    suite = "sha256:" + "c" * 64
    pins = GitHubSource(
        repository="org/service",
        repository_id=1,
        workflow_id=2,
        qa_key=issuer,
        qa_suite=suite,
        deployment_environment="staging",
        deployment_app_id=3,
    )
    with pytest.raises(ValueError):
        GitHubSource.model_validate({**pins.model_dump(), "observer": issuer})
    sha = "a" * 40
    artifact = "sha256:" + "b" * 64
    context = {"source_sha": sha, "attempt": 1, "binding": str(uuid4())}
    record = {
        "suite": suite,
        "report": "sha256:" + "a" * 64,
        "artifact": artifact,
        "passed": 2,
        "timestamp": 100,
    }
    message = {
        "purpose": "nexus.regression.v1",
        "context": context,
        "mission_version": 4,
        "result": "all_passed",
        "evidence": record,
    }
    signed = key.sign(encode(message).encode()).hex()
    common = {"timestamp": 100, "digest": artifact, "signature": "0" * 128}
    body = Inspection(
        source_sha=sha,
        run_id=4,
        mission_version=4,
        deployment_id=7,
        build=dict(common, subject="build") | {"timestamp": 98},
        runtime=dict(common, subject="runtime", deployment="7", healthy=True),
        regression=dict(record, signature=signed),
    )
    verify_regression(pins, context, body, 100)
    for changed in (dict(context, attempt=2), dict(context, binding=str(uuid4()))):
        with pytest.raises(InvalidSignature):
            verify_regression(pins, changed, body, 100)
    with pytest.raises(ValueError):
        verify_regression(pins, context, body, 99)
    deployment = {
        "id": 7,
        "sha": sha,
        "environment": "staging",
        "performed_via_github_app": {"id": 3},
    }
    status = {
        "id": 8,
        "state": "success",
        "environment": "staging",
        "performed_via_github_app": {"id": 3},
        "deployment_url": "https://api.github.com/repos/org/service/deployments/7",
        "created_at": "1970-01-01T00:01:39Z",
    }
    assert deployment_status(pins, body, deployment, status, 100)["status_id"] == 8
    for change in (
        {"id": True},
        {"id": 0},
        {"created_at": "1970-01-01T00:01:37Z"},
        {"state": "inactive"},
        {"environment": "other"},
        {"performed_via_github_app": {"id": 5}},
        {"created_at": "1970-01-01T00:01:41Z"},
    ):
        with pytest.raises(ValueError):
            deployment_status(pins, body, deployment, {**status, **change}, 100)


def test_tier_rehearsal_cannot_reuse_a_revision_or_change_environment():
    from nexus.delivery import TierRehearsal

    facts = {
        "base_commit": "1" * 64,
        "fixed_commit": "2" * 64,
        "before_digest": "3" * 64,
        "staged_digest": "4" * 64,
        "test_digest": "5" * 64,
        "before_report": "6" * 64,
        "after_report": "7" * 64,
        "failed_case": "test_active_pro",
        "passed": 8,
        "target": "loopback",
        "before": "standard",
        "after": "priority",
    }
    TierRehearsal.model_validate(facts)
    for key, value in (
        ("target", "production"),
        ("fixed_commit", facts["base_commit"]),
        ("staged_digest", facts["before_digest"]),
        ("after_report", facts["before_report"]),
        ("passed", 7),
        ("before", "priority"),
    ):
        with pytest.raises(ValueError):
            TierRehearsal.model_validate({**facts, key: value})


def test_external_stage_cannot_be_claimed_with_missing_or_unbounded_evidence():
    from nexus.delivery import ExternalStage, TierRehearsal

    facts = {
        "function": "nexus-p14-staging-abcdef01",
        "version": "1",
        "region": "ap-south-1",
        "package_digest": "a" * 64,
        "report_digest": "b" * 64,
        "observed_at": 100,
        "checks": 9,
    }
    proof = ExternalStage.model_validate(facts)
    for key, value in (
        ("version", "$LATEST"),
        ("region", "us-east-1"),
        ("checks", 8),
        ("function", "other"),
        ("report_digest", "invalid"),
    ):
        with pytest.raises(ValueError):
            ExternalStage.model_validate({**facts, key: value})
    route = {
        "base_commit": "1" * 64,
        "fixed_commit": "2" * 64,
        "before_digest": "3" * 64,
        "staged_digest": "4" * 64,
        "test_digest": "5" * 64,
        "before_report": "6" * 64,
        "after_report": "7" * 64,
        "failed_case": "test_active_pro",
        "passed": 8,
        "target": "aws_lambda",
        "before": "standard",
        "after": "priority",
    }
    TierRehearsal.model_validate({**route, "external": proof.model_dump()})
    with pytest.raises(ValueError):
        TierRehearsal.model_validate(route)
    with pytest.raises(ValueError):
        TierRehearsal.model_validate(
            {**route, "target": "loopback", "external": proof.model_dump()}
        )


def test_staging_receipt_scope_revocation_and_expiry(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from integration.stage_watch import publish
    from nexus.stage_guard import assess, subject

    key = Ed25519PrivateKey.generate()
    pin = tmp_path / "observer.pub"
    monkeypatch.setenv("NEXUS_STAGE_PIN", str(pin))
    monkeypatch.setenv("NEXUS_STAGE_FEED", str(tmp_path))
    cfg = SimpleNamespace(
        github=SimpleNamespace(qa_key=None, builder=None, observer=None),
        dispatch_public_hex=None,
    )
    facts = {
        "identity": {"tenant": "a", "mission": "one"},
        "delivery_digest": "x",
        "inspection_digest": "y",
        "regression": {"report": "z"},
    }
    assert assess(cfg, facts, 100)["state"] == "unavailable"
    pin.write_text(key.public_key().public_bytes_raw().hex())
    publish(tmp_path, key, facts, "matched", 100, "a" * 32, "f" * 64)

    def path(a):
        return tmp_path / (subject(a).split(":")[1] + ".json")

    old = assess(cfg, facts, 100)
    assert old["state"] == "matched"
    for t in [99, 280, 400]:
        assert assess(cfg, facts, t)["state"] == "expired"
    for field in facts:
        other = {**facts, field: "substitution"}
        path(other).write_bytes(path(facts).read_bytes())
        assert assess(cfg, other, 120)["state"] == "invalid"
    cfg.github.qa_key = pin.read_text()
    assert assess(cfg, facts, 120)["state"] == "invalid"
    cfg.github.qa_key = None
    publish(tmp_path, key, facts, "drift", 121, "b" * 32)
    assert assess(cfg, facts, 122)["state"] == "drift"
    publish(tmp_path, key, facts, "matched", 123, "c" * 32, "f" * 64)
    assert assess(cfg, facts, 124)["binding"] != old["binding"]
    pin.write_text(Ed25519PrivateKey.generate().public_key().public_bytes_raw().hex())
    assert assess(cfg, facts, 125)["state"] == "invalid"
    pin.unlink()
    assert assess(cfg, facts, 125)["state"] == "unavailable"


@pytest.mark.parametrize(
    ("now", "observed", "wait", "state"),
    [(100, 102, [2.1], "matched"), (100, 106, [], "expired"), (180, 0, [], "expired")],
)
def test_observer_relay_waits_for_small_clock_lead(monkeypatch, now, observed, wait, state):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from integration import kms_feed
    from nexus.canonical import sign

    clock = iter((now, observed))
    sleeps = []
    monkeypatch.setattr(kms_feed, "time", SimpleNamespace(time=lambda: next(clock), sleep=sleeps.append))
    signer = Ed25519PrivateKey.generate()
    pin = signer.public_key().public_bytes_raw().hex()
    receipt = sign({
        "subject": "mission",
        "purpose": "nexus.stage.v1",
        "observed": observed,
        "generation": "a" * 32,
        "result": "matched",
        "report": "b" * 64,
    }, signer)
    assert kms_feed.verify_for_publish(receipt, pin, "mission")["state"] == state
    assert sleeps == wait


def test_durable_high_water_mark(tmp_path):
    import pytest

    from nexus.stage_sequence import accept, initialize

    path = tmp_path / "state"
    initialize(path)
    receipt = {"subject": "incident", "sequence": 3, "result": "matched"}
    accept(path, receipt)
    accept(path, receipt)
    for bad in [{**receipt, "sequence": 2}, {**receipt, "result": "drift"}]:
        with pytest.raises(ValueError):
            accept(path, bad)
    accept(path, {**receipt, "subject": "other", "sequence": 1})
    with pytest.raises(FileExistsError):
        initialize(path)
    path.unlink()
    with pytest.raises(FileNotFoundError):
        accept(path, receipt)


def test_mission_renewal_gap_invalidates_previous_reviews(tmp_path):
    import pytest

    from nexus.stage_sequence import accept, initialize

    path = tmp_path / "cursor"
    initialize(path)

    def read(scope, seq, stamp, now, state="matched"):
        return accept(
            path,
            {"subject": scope, "sequence": seq, "observed": stamp, "result": state},
            now=now,
        )

    assert read("mission", 1, 10, 10) == 1
    assert read("mission", 2, 100, 101) == 1
    assert read("heartbeat", 3, 220, 220) == 3
    assert read("mission", 2, 100, 279) == 1
    with pytest.raises(ValueError):
        read("mission", 2, 100, 280)
    assert read("mission", 4, 279, 280) == 4
    with pytest.raises(ValueError):
        read("mission", 5, 278, 281)
    assert read("mission", 5, 281, 281, "drift") == 5
    assert read("mission", 6, 282, 282) == 6
    assert read("mission", 7, 283, 283) == 6
