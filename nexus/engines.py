"""Narrow native adapters. No target writes, approval or general-purpose command."""

from typing import Literal
from uuid import UUID

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from nexus.observe import Inspection, Observation, Rejected, Unavailable, observe, read


class ShadowPolicy(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    source_commit: str = Field(pattern=r"^[0-9a-f]{40}$")
    customer_id: str = Field(pattern=r"^cus_[a-zA-Z0-9_-]{1,64}$")
    environment: Literal["staging"]
    support_tier: Literal["priority"]


class WorkfloResult(Inspection):
    source_commit: str


class Submitted(BaseModel):
    proposal_id: UUID
    status: Literal["PROPOSED"]


async def probe(client, workflo):
    path, field = ("/v1/health", "service") if workflo else ("/health", "plane")
    try:
        response = await client.get(path, follow_redirects=False, timeout=3)
        payload = response.json()
        return (
            response.status_code == 200
            and isinstance(payload, dict)
            and payload.get("status") == "ok"
            and payload.get(field) == "control-plane"
        )
    except (httpx.HTTPError, ValueError):
        return False


async def execute_shadow(mid, refs, engines, policy, checkpoint):
    """Always checkpoint before each command. Ambiguous outcomes go to human review."""
    wf, hr, wf_key, hr_key = engines
    try:
        await checkpoint("workflo", None)
        inspection = await read(
            wf,
            f"/v2/runs/{refs.run}/missions",
            wf_key,
            WorkfloResult,
            {"org": str(refs.org), "project": str(refs.project)},
            command={},
            key=f"nx-{mid}-inspect",
        )
        if (
            inspection.run_id != refs.run
            or inspection.status != "completed"
            or inspection.source_commit != policy.source_commit
            or not inspection.evidence.digest
        ):
            raise Rejected("Inspection not eligible")
        await checkpoint("handrail", inspection)
        submitted = await read(
            hr,
            "/v1/change-proposals",
            hr_key,
            Submitted,
            key=f"nx-{mid}-shadow",
            command={
                "action_name": "customer.set_support_tier",
                "action_version": 1,
                "environment": policy.environment,
                "mode": "shadow",
                "parameters": {
                    "customer_id": policy.customer_id,
                    "support_tier": policy.support_tier,
                },
                "reason": f"Nexus shadow preview {mid}",
            },
        )
        await checkpoint("readback", submitted)
        mapped = refs.model_copy(
            update={"mission": inspection.id, "proposal": submitted.proposal_id}
        )

        async def before_proposal(mission):
            if (
                mission.status != "completed"
                or mission.evidence != inspection.evidence
                or mission.source_commit != inspection.source_commit
            ):
                raise Rejected("Inspection changed")
            await checkpoint("proposal_read", mission)

        result = await observe(mapped, *engines, before_proposal=before_proposal)
        if (
            result.workflo.status != "completed"
            or result.workflo.evidence != inspection.evidence
            or result.handrail.status != "PROPOSED"
            or result.handrail.reconciliation_required
            or (
                result.handrail.change
                and result.handrail.change.customer_id != policy.customer_id
            )
        ):
            raise Rejected("Readback mismatch")
        return Observation(
            observed_at=result.observed_at,
            workflo=result.workflo,
            handrail=result.handrail,
        )
    except (httpx.HTTPError, TimeoutError, ValidationError, Unavailable):
        raise Rejected("Shadow dispatch requires review") from None
