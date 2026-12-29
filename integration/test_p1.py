"""Invariants over the bounded v1 workflow and its dispatch boundary."""

from itertools import product
from uuid import uuid4

import httpx
import pytest

from nexus.control import FACTS, MOVES, Conflict, require_transition
from nexus.engines import ShadowPolicy, execute_shadow
from nexus.observe import Binding, Rejected


def test_complete_transition_product():
    states = {"awaiting_plan", "queued", "observed", "cancelled", "needs_review"}
    actions = set().union(*MOVES.values()) | FACTS | {"unknown"}
    for old, new, kind in product(states, states, actions):
        legal = (
            new in MOVES.get(old, {}).get(kind, ())
            or kind in FACTS
            and old == new
            and old in {"queued", "observed", "needs_review"}
        )
        if not legal:
            with pytest.raises(Conflict):
                require_transition(old, new, kind)
        else:
            require_transition(old, new, kind)
            if old in {"observed", "cancelled", "needs_review"}:
                assert kind in FACTS and old == new


def test_local_review_only_annotates_observed():
    from pydantic import ValidationError

    from nexus.events import Fact

    states = set(MOVES) | {
        "needs_review",
        "cancelled",
        "code_verified",
        "demo_complete",
    }
    for old, new in product(states, repeat=2):
        if old == new == "observed":
            require_transition(old, new, "shadow_reviewed")
        else:
            with pytest.raises(Conflict):
                require_transition(old, new, "shadow_reviewed")
    with pytest.raises(ValidationError):
        Fact(
            native_id=uuid4(),
            event_type="shadow_reviewed",
            evidence_digest="sha256:" + "a" * 64,
        )


def test_no_reordered_command_can_observe_before_acceptance():
    alphabet = [
        "plan_accepted",
        "mission_replanned",
        "cancelled",
        "observation_recorded",
        "dispatch_requires_reconciliation",
    ]
    for commands in product(alphabet, repeat=5):
        state = "awaiting_plan"
        accepted = False
        for action in commands:
            options = MOVES.get(state, {}).get(action, set())
            if not options:
                continue
            new = next(iter(options))
            require_transition(state, new, action)
            if action == "plan_accepted":
                assert not accepted
                accepted = True
            if new == "observed":
                assert accepted
            state = new


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["commit", "pending", "missing_evidence", "timeout"])
async def test_inspection_gate(fault):
    refs = Binding(**{k: uuid4() for k in Binding.model_fields})
    policy = ShadowPolicy(
        source_commit="a" * 40,
        customer_id="cus_101",
        environment="staging",
        support_tier="priority",
    )
    stages = []

    async def checkpoint(stage, previous):
        stages.append(stage)

    def reply(req):
        assert req.url.host == "wf.invalid" and req.method == "POST"
        if fault == "timeout":
            raise httpx.ReadTimeout("unavailable")
        return httpx.Response(
            201,
            json={
                "run_id": str(refs.run),
                "id": str(uuid4()),
                "mission_type": "admission_consistency_v1",
                "status": "pending" if fault == "pending" else "completed",
                "source_commit": "b" * 40
                if fault == "commit"
                else policy.source_commit,
                "evidence": {
                    "digest": None
                    if fault == "missing_evidence"
                    else "sha256:" + "a" * 64
                },
            },
        )

    async with (
        httpx.AsyncClient(
            base_url="https://wf.invalid", transport=httpx.MockTransport(reply)
        ) as wf,
        httpx.AsyncClient(
            base_url="https://hr.invalid", transport=httpx.MockTransport(reply)
        ) as hr,
    ):
        with pytest.raises(Rejected):
            await execute_shadow(
                uuid4(), refs, (wf, hr, "workflo", "handrail"), policy, checkpoint
            )
    assert stages == ["workflo"]
