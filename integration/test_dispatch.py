from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nexus.api import Config, Grant
from nexus.control import Scope
from nexus.dispatch import TOOLS, expected_stage, issue, permitted
from nexus.engines import ShadowPolicy


@pytest.mark.parametrize(
    "case",
    [
        "valid",
        "forged",
        "expired",
        "future",
        "wrong_worker",
        "wrong_tenant",
        "wrong_plan",
        "wrong_mission",
        "wrong_actor",
        "revoked",
        "rotated",
        "disabled",
        "key_changed",
        "extra_tool",
        "no_policy",
        "policy_change",
    ],
)
def test_authority(case):
    now = datetime.now(UTC)
    key = Ed25519PrivateKey.generate()
    actor, mid = uuid4(), uuid4()
    reviewer = Grant(
        actor=actor,
        role="reviewer",
        audience="nexus.v1",
        expires=now + timedelta(hours=1),
        step_up_until=now + timedelta(minutes=20),
    )
    slot = "a" * 64
    cfg = Config(
        scope=Scope(*(uuid4() for _ in range(4))),
        worker_id=uuid4(),
        binding_id=uuid4(),
        grants={slot: reviewer},
        signing_id="local",
        dispatch_public_hex=key.public_key().public_bytes_raw().hex(),
        policy=ShadowPolicy(
            source_commit="a" * 40,
            customer_id="cus_101",
            support_tier="priority",
            environment="staging",
        ),
    )
    plan = "sha256:" + "e" * 64
    doc = issue(cfg, reviewer, mid, plan, key, now)
    if case == "forged":
        doc["signature"] = "0" * 128
    if case == "expired":
        now += timedelta(minutes=5)
    if case == "future":
        now -= timedelta(seconds=1)
    if case == "wrong_worker":
        cfg = cfg.model_copy(update={"worker_id": uuid4()})
    if case == "wrong_tenant":
        cfg = cfg.model_copy(update={"scope": Scope(*(uuid4() for _ in range(4)))})
    if case == "wrong_plan":
        plan = "sha256:" + "f" * 64
    if case == "wrong_mission":
        mid = uuid4()
    if case == "wrong_actor":
        actor = uuid4()
    if case == "revoked":
        cfg.grants.clear()
    if case == "rotated":
        cfg.grants["b" * 64] = cfg.grants.pop(slot)
    if case == "disabled":
        cfg = cfg.model_copy(update={"enabled": False})
    if case == "key_changed":
        cfg = cfg.model_copy(update={"dispatch_public_hex": "a" * 64})
    if case == "extra_tool":
        doc["tools"].append("unknown")
    if case == "no_policy":
        cfg = cfg.model_copy(update={"policy": None})
    if case == "policy_change":
        cfg = cfg.model_copy(
            update={"policy": cfg.policy.model_copy(update={"customer_id": "cus_102"})}
        )
    assert permitted(cfg, doc, actor, mid, plan, now) is (case == "valid")


def test_durable_call_order():
    for index in range(len(TOOLS) + 1):
        for tool in (*TOOLS, "approve", "unknown"):
            assert expected_stage(TOOLS[:index], tool) == (
                index < len(TOOLS) and TOOLS[index] == tool
            )
    assert not expected_stage(("handrail",), "handrail")
