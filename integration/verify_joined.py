"""Cross-check an archived P10 journal and graph at their observation time.

Expected identity and all three key pins must come from a trusted channel.
No time-of-use, human authentication or production release claims are made.
"""

import argparse
from datetime import datetime
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from nexus.audit import parse, verify_records
from nexus.canonical import digest, encode
from nexus.delivery import GitHubSource, Inspection, evaluate


def verify(graph, journal, identity, nexus_key, provider):
    public = Ed25519PublicKey.from_public_bytes(bytes.fromhex(nexus_key))
    a = verify_records(journal, public, identity)
    body = {k: v for k, v in graph.items() if k != "signature"}
    public.verify(bytes.fromhex(graph["signature"]), encode(body).encode())
    r = body["record"]
    if (
        body["schema"] != "nexus.graph.v1"
        or digest(r) != body["record_digest"]
        or r["authority"] != "shadow_only"
        or r["assessment"]["facts_digest"] != a["facts_digest"]
        or {k: v for k, v in r["assessment"].items() if k != "evaluated_at"}
        != {k: v for k, v in a.items() if k != "evaluated_at"}
    ):
        raise ValueError("Graph and journal differ")
    d = r["delivery"]
    link = a["candidate"]["link"]
    evidence = d["context"]
    pins = GitHubSource.model_validate(provider)
    observation = Inspection.model_validate(
        {k: d[k] for k in Inspection.model_fields if k in d}
    )
    if (
        len({pins.builder, pins.observer, nexus_key}) != 3
        or pins.qa_key == nexus_key
        or a["execution_allowed"] is not False
        or a["authority"] != "shadow_only"
        or a["qa"]
        != (
            "passed"
            if observation.regression
            and not observation.regression.routing
            and pins.qa_plan_digest == identity["plan_digest"]
            else "unproven"
        )
        or a.get("regression") != d.get("regression")
        or a.get("provider_status") != d.get("provider_status")
        or not pins.builder
        or not pins.observer
        or a["comparison"] != "matched"
        or a["relationship"] != "reviewed"
        or a["candidate"]["status"] != "reviewed"
        or not a["candidate"]["reviewer"]
        or a["candidate"]["proposer"] == a["candidate"]["reviewer"]
        or not a["policy_current"]
        or a["business_receipt"] is not None
        or link != a["proposable_link"]
        or link["delivery_digest"] != a["delivery_digest"]
        or not a["inspection_digest"]
        or not a["workflo_id"]
        or not a["inspected_run"]
        or a["workflo_status"] != "completed"
        or a["handrail_status"] != "PROPOSED"
        or a["preview"] != "current"
        or not a["handrail_id"]
        or any(link[k] != v for k, v in identity.items())
        or any(
            evidence[k] != identity[k]
            for k in (
                "mission",
                "tenant",
                "workspace",
                "project",
                "binding",
                "environment",
                "plan_digest",
            )
        )
        or d["mission_version"] != identity["version"]
        or d["id"] != link["delivery_id"]
        or not a["inspected_sha"]
        == a["planned_source"]
        == link["affected_sha"]
        == link["candidate_sha"]
        == observation.source_sha
        == evidence["source_sha"]
        or any(d[k] != v for k, v in a["delivery"].items())
        or any(
            evidence[k] != d[k]
            for k in (
                "repository",
                "repository_id",
                "workflow_id",
                "run_id",
                "attempt",
                "ci",
                "pull_number",
            )
        )
        or any(
            link[k] != d[k]
            for k in ("repository", "repository_id", "workflow_id", "run_id", "attempt")
        )
        or (pins.repository, pins.repository_id, pins.workflow_id)
        != (d["repository"], d["repository_id"], d["workflow_id"])
        or evaluate(
            pins,
            evidence,
            observation,
            int(datetime.fromisoformat(a["evaluated_at"]).timestamp()),
        )
        != "matched"
    ):
        raise ValueError("Incomplete or inconsistent staging evidence")
    return {
        "mission": identity["mission"],
        "source": a["inspected_sha"],
        "review": a["record_set"]["counts"],
        "qa": a["qa"],
        "execution_allowed": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--observer-key", type=Path, help="Independently pinned staging public key"
    )
    args = parser.parse_args()

    prefix = next(
        p for p in ("p14", "p13", "p12", "p10") if any(args.folder.glob(f"{p}-*"))
    )
    current = prefix != "p10"

    def read(name):
        path = args.folder / f"{prefix}-{name}.json"
        if path.stat().st_size > 16_777_216:
            raise ValueError("Oversized record")
        return parse(path.read_text())

    if regression := read("graph")["record"]["delivery"].get("regression"):
        import hashlib

        report = args.folder / (
            f"{prefix}-workflo.json" if current else "p11-workflo.json"
        )
        if report.stat().st_size > 16_777_216:
            raise ValueError("Oversized report")
        raw = report.read_bytes()
        if "sha256:" + hashlib.sha256(raw).hexdigest() != regression["report"]:
            raise ValueError("Regression report differs from signed digest")
        if prefix in ("p14", "p13"):
            from integration.tier_stage import BASE, FIX, GREEN, RED, SUITE

            proof = regression["routing"]
            for key, expected in (
                ("base_commit", RED),
                ("fixed_commit", GREEN),
                ("test_digest", SUITE),
                ("before_digest", BASE),
                ("staged_digest", FIX),
            ):
                if proof[key] != expected:
                    raise ValueError("Unexpected application or test revision")
            from nexus.tier_reports import check

            for label in ("before", "after"):
                path = args.folder / f"{prefix}-{label}.xml"
                with path.open("rb") as stream:
                    xml = stream.read(1_100_001)
                if hashlib.sha256(xml).hexdigest() != proof[label + "_report"]:
                    raise ValueError("Staging JUnit differs from signed digest")
                check(xml, original=label == "before")
        if current:
            cases = parse(raw.decode())
            facts = read("graph")["record"]["assessment"]
            case = cases[-1]
            old, inspected = case["observations"]
            if (
                len(cases) != regression["passed"]
                or case["case"] != "workflo.inspection.revision_retention"
                or inspected["run"] != facts["inspected_run"]
                or inspected["source"] != facts["inspected_sha"]
                or old["source"] == inspected["source"]
                or old["run"] == inspected["run"]
                or not old["proof"]
                or not inspected["proof"]
            ):
                raise ValueError("Regression does not cover the inspected revision")
    elif current:
        raise ValueError("P12 requires a regression report")
    verified = verify(
        read("graph"),
        read("journal"),
        read("context"),
        (args.folder / f"{prefix}-public.hex").read_text().strip(),
        read("delivery")["provider"],
    )
    if prefix in ("p14", "p13"):
        verified["synthetic_routing"] = {
            "failed_before": proof["failed_case"],
            "passed_after": proof["passed"],
            "staging": proof["target"],
            "fixed_commit": proof["fixed_commit"],
        }
    if prefix == "p14":
        from integration.external_staging import verify as verify_external

        if proof["external"] != verify_external(args.folder):
            raise ValueError("External deployment evidence differs from signed report")
        verified["external_staging"] = proof["external"]
    snapshot = read("journal")["record"]["assessment"]
    if "stage_guard" in snapshot or args.observer_key:
        from nexus.stage_guard import subject, validate

        if not args.observer_key:
            raise ValueError("Supply --observer-key for signed staging evidence")
        pins = read("delivery")["provider"]
        receipt = snapshot["stage_guard"]["receipt"]
        guard = validate(
            receipt,
            args.observer_key.read_text().strip(),
            subject(snapshot),
            datetime.fromisoformat(snapshot["evaluated_at"]).timestamp(),
            [
                pins["builder"],
                pins["observer"],
                pins["qa_key"],
                (args.folder / f"{prefix}-public.hex").read_text().strip(),
            ],
        )
        # The continuity window is a Nexus-signed local ledger fact.
        if "window" in snapshot["stage_guard"]:
            window = snapshot["stage_guard"]["window"]
            if type(window) is not int or not 0 < window <= receipt["sequence"]:
                raise ValueError("Invalid review window")
            guard["window"] = window
        if guard["state"] != "matched" or guard != snapshot["stage_guard"]:
            raise ValueError("Invalid historical staging observation")
        verified["stage_guard"] = "matched_at_review"
    print(encode(verified))
