"""Standalone CI uses native API contract doubles and a real disposable PostgreSQL."""

import json
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest

from integration.api_checks import exercise_api
from nexus.observe import Binding


@pytest.mark.asyncio
async def test_disposable_control_plane():
    if not os.getenv("NEXUS_TEST_DSN"):
        pytest.skip("Use integration/run_pg.py --nexus")
    refs = Binding(**{name: uuid4() for name in Binding.model_fields})
    inspections = {str(refs.mission)}
    proposals = {str(refs.proposal)}

    stamp = datetime.now(UTC)
    revision = 1

    def set_revision(value):
        nonlocal revision
        revision = value

    def reply(request):
        host = request.url.host
        path = request.url.path
        if (host, path) in {("wf", "/v1/health"), ("hr", "/health")}:
            return httpx.Response(
                200,
                json={
                    "service" if host == "wf" else "plane": "control-plane",
                    "status": "ok",
                },
            )
        assert request.headers["Authorization"] == "Bearer " + host
        identifier = path.split("/")[-1]
        if host == "wf":
            assert dict(request.url.params) == {
                "org": str(refs.org),
                "project": str(refs.project),
            }
            if request.method == "POST":
                assert path == f"/v2/runs/{refs.run}/missions"
                identifier = str(uuid4())
                inspections.add(identifier)
            else:
                assert (
                    request.method == "GET"
                    and path == f"/v2/missions/{identifier}"
                    and identifier in inspections
                )
            return httpx.Response(
                200,
                json={
                    "id": identifier,
                    "run_id": str(refs.run),
                    "mission_type": "admission_consistency_v1",
                    "status": "completed",
                    "source_commit": "a" * 40,
                    "evidence": {"digest": "sha256:" + "e" * 64},
                },
            )
        assert host == "hr"
        if request.method == "POST":
            assert path == "/v1/change-proposals"
            payload = json.loads(request.content)
            assert payload["mode"] == "shadow" and payload["environment"] == "staging"
            assert payload["action_name"] == "customer.set_support_tier"
            assert payload["parameters"] == {
                "customer_id": "cus_101",
                "support_tier": "priority",
            }
            identifier = str(uuid4())
            proposals.add(identifier)
            return httpx.Response(
                202, json={"proposal_id": identifier, "status": "PROPOSED"}
            )
        assert (
            request.method == "GET"
            and path == f"/v1/change-proposals/{identifier}"
            and identifier in proposals
        )
        return httpx.Response(
            200,
            json={
                "proposal": {
                    "id": identifier,
                    "tenant_id": str(refs.tenant),
                    "environment_id": str(refs.environment),
                    "action_name": "customer.set_support_tier",
                    "action_version": 1,
                    "revision": revision,
                    "reconciliation_required": False,
                    "mode": "shadow",
                    "status": "PROPOSED",
                    "preview_digest": "f" * 64,
                    "parameters": {
                        "customer_id": "cus_101",
                        "support_tier": "priority",
                    },
                    "policy_version": 1,
                    "expires_at": (stamp + timedelta(minutes=10)).isoformat(),
                },
                "snapshot": {
                    "row_count": 1,
                    "proposal_id": identifier,
                    "tenant_id": str(refs.tenant),
                    "created_at": stamp.isoformat(),
                    "redacted_diff": [
                        {
                            "before": {"support_tier": "standard"},
                            "after": {"support_tier": "priority"},
                        }
                    ],
                },
            },
        )

    async with (
        httpx.AsyncClient(
            base_url="https://wf", transport=httpx.MockTransport(reply)
        ) as wf,
        httpx.AsyncClient(
            base_url="https://hr", transport=httpx.MockTransport(reply)
        ) as hr,
    ):
        await exercise_api(refs, (wf, hr, "wf", "hr"), set_revision=set_revision)
    if os.getenv("NEXUS_BROWSER") == "review":
        assert len(inspections) == len(proposals) == 2
    else:
        assert len(inspections) == len(proposals) == 3
