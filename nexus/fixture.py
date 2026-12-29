"""Fixed, in-process development checks. No uploaded code, shell or model."""

import inspect
from difflib import unified_diff

from nexus.canonical import digest, sign


def baseline(paid):
    return "standard"


def candidate(paid):
    return "priority" if paid else "standard"


def regression(signup):
    return [
        {"paid": paid, "expected": expected, "actual": signup(paid)}
        for paid, expected in [(True, "priority"), (False, "standard")]
    ]


def fixture(scenario):
    before, after = map(inspect.getsource, (baseline, candidate))
    return {
        "scenario": scenario,
        "repository": "nexus/fixture.py",
        "origin": "fixture_supplied",
        "profile": "development-only",
        "baseline": digest(before),
        "candidate": digest(after),
        "tests": digest(inspect.getsource(regression)),
        "diff": "".join(
            unified_diff(
                before.splitlines(True), after.splitlines(True), "baseline", "candidate"
            )
        ),
        "steps": ["regression", "preview", "review", "apply", "readback"],
        "customers": list("ABCDE"),
        "action": "customer.set_support_tier@1",
        "max_rows": 1,
        "before": "standard",
        "after": "priority",
        "policy": "synthetic.individual.v1",
        "deployment": "none",
    }


def check(m, signer):
    before, after = regression(baseline), regression(candidate)
    passed = [x["actual"] for x in before] == ["standard", "standard"] and [
        x["actual"] for x in after
    ] == ["priority", "standard"]
    return sign(
        {
            "assurance": "fixture_only",
            "mission": str(m["id"]),
            "plan": m["digest"],
            "baseline": before,
            "candidate": after,
            "qa": "pass" if passed else "fail",
            "isolation": "unqualified",
        },
        signer,
    )


async def apply_one(db, tenant, mid, preview, stale):
    customer = preview["customer"]
    if stale:
        await db.execute(
            "UPDATE nexus.demo_customers SET revision=revision+1 WHERE mission=$1 AND customer=$2",
            mid,
            customer,
        )
    revision = await db.fetchval(
        """UPDATE nexus.demo_customers SET tier='priority',revision=revision+1
        WHERE mission=$1 AND customer=$2 AND tier='standard' AND revision=$3 RETURNING revision""",
        mid,
        customer,
        preview["revision"],
    )
    if revision is None:
        return False
    await db.execute(
        "INSERT INTO nexus.demo_receipts(tenant,mission,customer,preview,revision) VALUES($1,$2,$3,$4,$5)",
        tenant,
        mid,
        customer,
        digest(preview),
        revision,
    )
    return True


async def readback(db, mid, preview):
    return await db.fetchrow(
        """SELECT receipt,tier,c.revision FROM nexus.demo_customers c
      JOIN nexus.demo_receipts r USING(tenant,mission,customer)
      WHERE mission=$1 AND customer=$2 AND r.preview=$3 AND c.revision=r.revision
      AND tier='priority' AND c.revision=$4""",
        mid,
        preview["customer"],
        digest(preview),
        preview["revision"] + 1,
    )
