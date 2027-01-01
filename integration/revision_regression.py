"""Regression for dropped or cross-wired Workflo inspection revisions."""

from nexus.observe import Inspection


async def check(client, headers, org, project, original, other, expected, previous):
    observations = []
    for mission, sha in [(other, previous), (original, expected)]:
        response = await client.get(
            "/v2/missions/" + mission["id"],
            params={"org": org, "project": project},
            headers=headers,
        )
        row = Inspection.model_validate(response.raise_for_status().json())
        if (str(row.id), str(row.run_id), row.source_commit, row.status) != (
            mission["id"],
            mission["run_id"],
            sha,
            "completed",
        ) or row.evidence.digest != mission["evidence"]["digest"]:
            raise ValueError("Revision or proof changed between admission and readback")
        observations.append(
            {
                "run": str(row.run_id),
                "source": row.source_commit,
                "proof": row.evidence.digest,
            }
        )
    if expected == previous or original["run_id"] == other["run_id"]:
        raise ValueError("Regression needs two distinct runs and revisions")
    return {
        "case": "workflo.inspection.revision_retention",
        "observations": observations,
    }
