"""Exercise the pinned support-tier probe and Handrail Edge on disposable loopback staging."""

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from integration.joined import handrail
from integration.tier_stage import stage
from nexus.observe import Details


async def review(tmp):
    async with handrail(tmp) as (client, info):
        headers = {"authorization": "Bearer " + info["token"]}
        path = "/v1/change-proposals"
        dispatch = await client.post(
            path,
            headers={**headers, "idempotency-key": str(uuid4())},
            json={
                "mode": "shadow",
                "environment": "staging",
                "action_name": "customer.set_support_tier",
                "action_version": 1,
                "parameters": {"customer_id": "cus_101", "support_tier": "priority"},
                "reason": "Verify a typed shadow proposal on disposable staging",
            },
        )
        dispatch.raise_for_status()
        sources = info["sources"]
        if len(sources) != 5 or len({s["proposal"] for s in sources}) != 5:
            raise ValueError("Expected five distinct record previews")
        if {s["customer"] for s in sources} != set(
            json.loads((tmp / "affected.json").read_text())
        ):
            raise ValueError("Preview set differs from the five affected customers")
        for source in sources:
            response = await client.get(f"{path}/{source['proposal']}", headers=headers)
            response.raise_for_status()
            proposal = Details.model_validate(response.json()).proposal
            if (
                str(proposal.id) != source["proposal"]
                or str(proposal.tenant_id) != info["tenant"]
                or str(proposal.environment_id) != info["environment"]
                or proposal.status != "PROPOSED"
                or proposal.reconciliation_required
                or not proposal.preview_digest
                or proposal.change is None
                or not proposal.change.previewed_at
                <= datetime.now(UTC)
                < proposal.change.expires_at
                or proposal.change.customer_id != source["customer"]
                or proposal.change.before != "standard"
                or proposal.change.after != "priority"
            ):
                raise ValueError("Preview differs from the expected record or scope")


def main():
    if not __debug__:
        raise RuntimeError("Qualification requires assertions")
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        with stage(tmp, tmp, prefix="local") as regression:
            asyncio.run(review(tmp))
        print(
            json.dumps(
                {
                    "scope": "disposable_loopback",
                    "mode": "shadow",
                    "failed_case": regression["failed_case"],
                    "passing_controls_after_fix": regression["passed"],
                    "staged_digest": regression["staged_digest"],
                    "reviewed_preview_details": 5,
                    "target_mutations": 0,
                }
            )
        )


if __name__ == "__main__":
    main()
