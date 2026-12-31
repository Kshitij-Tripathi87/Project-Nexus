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
