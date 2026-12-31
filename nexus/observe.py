"""Read-only engine observations. No write, approval or verdict interface."""

import asyncio
import os
import sys
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

import httpx
from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
    StrictBool,
    ValidationError,
    model_validator,
)


class Binding(BaseModel, extra="forbid", frozen=True):
    org: UUID
    project: UUID
    run: UUID
    mission: UUID
    tenant: UUID
    environment: UUID
    proposal: UUID


class Evidence(BaseModel):
    digest: str | None = Field(pattern=r"^sha256:[a-f0-9]{64}$")


class Inspection(BaseModel):
    source_commit: str | None = Field(default=None, pattern="^[0-9a-f]{40}$")
    id: UUID
    run_id: UUID
    mission_type: Literal["admission_consistency_v1"]
    status: Literal[
        "pending", "completed", "failed", "blocked", "cancelled", "timed_out"
    ]
    evidence: Evidence


class StoredChange(BaseModel, extra="forbid"):
    before: str = Field(pattern=r"^[a-z_]{1,40}$")
    after: Literal["priority"]
    policy_version: int = Field(strict=True, ge=1)
    previewed_at: AwareDatetime
    expires_at: AwareDatetime


class TierChange(StoredChange):
    customer_id: str = Field(exclude=True, pattern=r"^cus_[a-zA-Z0-9_-]{1,64}$")


class Proposal(BaseModel):
    id: UUID
    tenant_id: UUID
    environment_id: UUID
    action_name: Literal["customer.set_support_tier"]
    action_version: Literal[1]
    mode: Literal["shadow"]
    status: Literal[
        "PROPOSED",
        "PENDING_REVIEW",
        "APPROVED",
        "APPLYING",
        "APPLIED",
        "STALE",
        "FAILED",
        "REJECTED",
        "EXPIRED",
        "UNDO_PENDING",
        "UNDONE",
        "UNDO_BLOCKED",
    ]
    revision: int = Field(strict=True, ge=0)
    reconciliation_required: StrictBool
    preview_digest: str | None = Field(default=None, pattern="^[a-f0-9]{64}$")

    # Only the allowlisted subset derived from the native snapshot is exposed.
    change: TierChange | None = None


class Details(BaseModel):
    proposal: Proposal

    @model_validator(mode="before")
    @classmethod
    def select_change(cls, raw):
        if not isinstance(raw, dict) or not isinstance(raw.get("proposal"), dict):
            return raw
        source = dict(raw["proposal"], change=None)
        raw = dict(raw, proposal=source)
        if not source.get("preview_digest") or not raw.get("snapshot"):
            return raw
        try:
            snapshot, source = raw["snapshot"], raw["proposal"]
            (row,) = snapshot["redacted_diff"]
            args = source["parameters"]
            if (
                snapshot["row_count"] == 1
                and snapshot["proposal_id"] == source["id"]
                and snapshot["tenant_id"] == source["tenant_id"]
                and row["after"]["support_tier"] == args["support_tier"]
            ):
                source["change"] = TierChange(
                    customer_id=args["customer_id"],
                    before=row["before"]["support_tier"],
                    after=args["support_tier"],
                    policy_version=source["policy_version"],
                    previewed_at=snapshot["created_at"],
                    expires_at=source["expires_at"],
                )
        except (KeyError, TypeError, ValueError):
            # Older or redacted observations cannot be reviewed.
            pass
        return raw


class Observation(BaseModel):
    schema_version: Literal[1] = 1
    observed_at: datetime
    workflo: Inspection
    handrail: Proposal
    verdict: Literal["unverified"] = "unverified"


class StoredProposal(Proposal, extra="forbid"):
    change: StoredChange | None = None


class StoredObservation(Observation, extra="forbid"):
    """Validate persisted evidence without reintroducing the excluded target ID."""
    handrail: StoredProposal


class Unavailable(RuntimeError):
    """Temporary read failure."""


class Rejected(Unavailable):
    """Permanent contract or identity error."""


async def read(client, path, token, model, params=None, *, command=None, key=None):
    # Never forward identity across a redirect or include raw responses in errors.
    if not token or not token.isascii() or any(not 33 <= ord(c) <= 126 for c in token):
        raise Rejected("Invalid engine identity")
    async with asyncio.timeout(10):
        async with client.stream(
            "POST" if command is not None else "GET",
            path,
            params=params,
            follow_redirects=False,
            headers={
                "Authorization": "Bearer " + token,
                **({"Idempotency-Key": key} if key else {}),
            },
            json=command if command else None,
            timeout=5,
        ) as response:
            if response.status_code in {429, 500, 502, 503, 504}:
                raise Unavailable(f"Engine returned HTTP {response.status_code}")
            if response.status_code not in (
                {200, 201, 202} if command is not None else {200}
            ):
                raise Rejected("Unexpected engine response")
            if (
                response.headers.get("content-type", "").split(";")[0].strip()
                != "application/json"
            ):
                raise Rejected("Expected engine JSON")
            body = bytearray()
            async for chunk in response.aiter_bytes():
                if len(body) + len(chunk) > 1_048_576:
                    raise Rejected("Engine response exceeds limit")
                body.extend(chunk)
            return model.model_validate_json(body)


async def observe(
    binding, workflo, handrail, workflo_token, handrail_token, *, before_proposal=None
):
    try:
        mission = await read(
            workflo,
            f"/v2/missions/{binding.mission}",
            workflo_token,
            Inspection,
            {"org": str(binding.org), "project": str(binding.project)},
        )
        if (mission.id, mission.run_id) != (binding.mission, binding.run):
            raise Rejected("Workflo binding mismatch")
        if before_proposal:
            await before_proposal(mission)
        proposal = (
            await read(
                handrail,
                f"/v1/change-proposals/{binding.proposal}",
                handrail_token,
                Details,
            )
        ).proposal
        if (proposal.id, proposal.tenant_id, proposal.environment_id) != (
            binding.proposal,
            binding.tenant,
            binding.environment,
        ):
            raise Rejected("Handrail binding mismatch")
        return Observation(
            observed_at=datetime.now(UTC), workflo=mission, handrail=proposal
        )
    except ValidationError:
        raise Rejected("Engine contract invalid") from None
    except (httpx.HTTPError, TimeoutError):
        raise Unavailable("Engine unavailable or contract invalid") from None


def origin(name):
    url = httpx.URL(os.environ[name])
    if (
        not url.host
        or url.userinfo
        or url.raw_path != b"/"
        or url.fragment
        or not (
            url.scheme == "https" or (url.scheme == "http" and url.host == "127.0.0.1")
        )
    ):
        raise ValueError("Invalid engine origin")
    return url


async def main():
    binding = Binding.model_validate_json(sys.stdin.buffer.read(4097))
    wf, hr = origin("WORKFLO_ORIGIN"), origin("HANDRAIL_ORIGIN")
    if wf == hr:
        raise ValueError("Separate engine origins required")
    async with (
        httpx.AsyncClient(base_url=wf, trust_env=False) as workflo,
        httpx.AsyncClient(base_url=hr, trust_env=False) as handrail,
    ):
        result = await observe(
            binding,
            workflo,
            handrail,
            os.environ["WORKFLO_TOKEN"],
            os.environ["HANDRAIL_TOKEN"],
        )
        print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyError, ValueError, Unavailable, httpx.InvalidURL):
        sys.exit(
            "Observation unavailable. Check engine configuration, scope and contracts."
        )
