from uuid import uuid4

import httpx
import pytest

from nexus.observe import Binding, Unavailable, observe, origin


@pytest.mark.parametrize(
    "value",
    [
        "http://example.invalid",
        "https://example.invalid/path",
        "https://user@example.invalid",
        "https://example.invalid/?test",
        "https://example.invalid/#test",
    ],
)
def test_origins(monkeypatch, value):
    monkeypatch.setenv("ORIGIN", value)
    with pytest.raises(ValueError):
        origin("ORIGIN")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fault",
    [
        "redirect",
        "denied",
        "oversize",
        "malformed",
        "timeout",
        "live",
        "unknown",
        "wrong_id",
    ],
)
async def test_no_partial_success(fault):
    b = Binding(**{key: uuid4() for key in Binding.model_fields})
    calls = []

    def engine(req):
        calls.append(req.url.host)
        assert req.method == "GET"
        if req.url.host == "wf":
            assert req.headers["Authorization"] == "Bearer wf-test"
            assert req.url.params["org"] == str(b.org)
            assert req.url.params["project"] == str(b.project)
            return httpx.Response(
                200,
                json={
                    "id": str(b.mission),
                    "run_id": str(b.run),
                    "mission_type": "admission_consistency_v1",
                    "status": "completed",
                    "evidence": {"digest": None},
                },
            )
        assert req.headers["Authorization"] == "Bearer hr-test"
        if fault == "timeout":
            raise httpx.ReadTimeout("private")
        if fault == "redirect":
            return httpx.Response(302, headers={"Location": "https://wf/"})
        if fault == "denied":
            return httpx.Response(403, text="private")
        if fault in ("malformed", "oversize"):
            return httpx.Response(
                200,
                headers={"Content-Type": "application/json"},
                content=b"{" if fault == "malformed" else b"x" * 1048577,
            )
        return httpx.Response(
            200,
            json={
                "proposal": {
                    "id": str(uuid4() if fault == "wrong_id" else b.proposal),
                    "tenant_id": str(b.tenant),
                    "environment_id": str(b.environment),
                    "action_name": "customer.set_support_tier",
                    "action_version": 1,
                    "revision": 1,
                    "reconciliation_required": False,
                    "mode": "live" if fault == "live" else "shadow",
                    "status": "UNRECOGNIZED" if fault == "unknown" else "PROPOSED",
                }
            },
        )

    def client(host):
        return httpx.AsyncClient(
            base_url="https://" + host, transport=httpx.MockTransport(engine)
        )

    async with client("wf") as wf, client("hr") as hr:
        with pytest.raises(Unavailable) as exc:
            await observe(b, wf, hr, "wf-test", "hr-test")
        assert "private" not in str(exc.value)
        assert calls == ["wf", "hr"]


def test_redacted_change_round_trip():
    from pydantic import ValidationError

    from nexus.observe import StoredChange, TierChange

    native = TierChange(
        customer_id="cus_demo",
        before="standard",
        after="priority",
        policy_version=1,
        previewed_at="2026-12-31T03:00:00Z",
        expires_at="2026-12-31T03:30:00Z",
    )
    stored = native.model_dump(mode="json")
    assert "customer_id" not in stored
    assert StoredChange.model_validate(stored).model_dump(mode="json") == stored
    with pytest.raises(ValidationError):
        TierChange.model_validate(stored)
    with pytest.raises(ValidationError):
        StoredChange.model_validate({**stored, "customer_id": "cus_demo"})
