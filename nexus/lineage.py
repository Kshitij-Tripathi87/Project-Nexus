"""Read-only links. Never update delivery, authorization or release state."""


def graph(proof, assessment):
    investigation = proof["investigation"]
    edge = investigation["references"][0]
    job = proof["job"]
    nodes = []

    def add(key, label, status, detail, ref=None, parents=()):
        nodes.append(
            {
                "id": key,
                "label": label,
                "status": status,
                "detail": detail,
                "digest": ref,
                "parents": list(parents),
            }
        )

    add(
        "mission", "Plan", "Bound", f"Shadow job · lease {job['generation']}", job["id"]
    )
    add(
        "caller",
        edge["caller"],
        "Inspected",
        f"Calls {edge['symbol']} at line {edge['line']}",
        investigation["files"][edge["caller"]],
        ["mission"],
    )
    add(
        "source",
        edge["definition"],
        "Inspected",
        "Original routing function",
        proof["original"],
        ["caller"],
    )
    add(
        "patch",
        "Proposal",
        "Signed",
        "Active Pro routing",
        proof["proposal"],
        ["source"],
    )
    add("artifact", "Package", "Pinned", "Candidate ZIP", proof["artifact"], ["patch"])
    add(
        "suite",
        "QA suite",
        "Pinned",
        "Independent regression controls",
        proof["suite"],
        ["source"],
    )
    add(
        "qa",
        "QA receipt",
        "Signed",
        "8 tests · 11 paired requests",
        proof["review"],
        ["artifact", "suite"],
    )
    delivery = assessment.get("delivery") or {}
    runtime = delivery.get("runtime") or {}
    runtime_id = runtime.get("digest")
    same = runtime_id in (proof["artifact"], "sha256:" + proof["artifact"])
    add(
        "runtime",
        "Deployment",
        "Digest match" if same else "Different" if runtime_id else "Missing",
        "Runtime digest only. Check observation freshness in Delivery."
        if runtime_id
        else "Deployment observer required",
        runtime_id,
        ["artifact"] if same else ["mission"],
    )
    items = (assessment.get("record_set") or {}).get("items", [])
    add(
        "review",
        "Handrail",
        "Reported" if items else "Missing",
        f"{len(items)} shadow previews" if items else "Staging previews required",
        parents=["mission"],
    )
    for row in items:
        add(
            "record-" + str(row["slot"]),
            f"Record {row['slot']}",
            "Reported",
            "Snapshot only. Check current status in Record review.",
            row["preview"].get("preview_digest"),
            ["review"],
        )
    return nodes
