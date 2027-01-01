"""Read-only admission of separate QA microVM receipts. No host execution."""

import argparse
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from workflo_schema.contracts.receipt import SignedReceiptV5, decode_dsse_payload

from integration.lambda_package import package_candidate
from integration.p18.verify_change import sha
from integration.p18.verify_change import verify as verify_change
from integration.tier_stage import BASE, RED, SUITE, pinned
from nexus.audit import parse
from nexus.canonical import digest, encode
from nexus.isolation import Expectations, inspect_receipt, read


def payload(raw):
    return decode_dsse_payload(
        SignedReceiptV5.model_validate(parse(raw.decode())).envelope
    )


def verify(folder, pins):
    now = datetime.now(UTC)
    # Freeze a bounded snapshot so both verification passes see identical bytes.
    names = (
        "gate.json",
        "worker.json",
        "candidate.py",
        "candidate.zip",
        "before.xml",
        "after.xml",
        "change.json",
        "qa.json",
    )
    files = {name: read(folder / name) for name in names}
    with tempfile.TemporaryDirectory() as tmp:
        for name, raw in files.items():
            (Path(tmp) / name).write_bytes(raw)
        result = verify_change(Path(tmp), pins, now)
    worker = Expectations.model_validate(pins["worker"])
    before = Expectations.model_validate(pins["before_runner"])
    after = Expectations.model_validate(pins["after_runner"])
    if (
        before.host != after.host
        or before.host == worker.host
        or before.public_hex != after.public_hex
        or bytes.fromhex(before.public_hex)
        in {
            bytes.fromhex(k)
            for k in (worker.public_hex, pins["release_key"], pins["qa_key"])
        }
        or before.signer_id != after.signer_id
        or worker.signer_id == after.signer_id
    ):
        raise ValueError("QA authority not separate")
    for field in ("attempt_id", "receipt_id", "sandbox_id"):
        if len({getattr(v, field) for v in (worker, before, after)}) != 3:
            raise ValueError("reused execution identity")
    decision = parse(files["qa.json"].decode())
    previous = datetime.fromisoformat(payload(files["worker.json"]).issued_at)
    base_artifact = sha(package_candidate(pinned(RED, "tier.py", BASE)))
    for label, expected, artifact, verdict in [
        ("before", before, base_artifact, "fail"),
        ("after", after, result["artifact"], "pass"),
    ]:
        raw = read(folder / (label + ".v5.json"))
        status = inspect_receipt(raw, expected, now)
        record = payload(raw)
        manifest = {
            "purpose": "nexus.shadow.tier-check.v1",
            "stage": label,
            "tenant": pins["tenant"],
            "mission": pins["mission"],
            "grant": pins["grant_digest"],
            "worker": sha(files["worker.json"]),
            "artifact": artifact,
            "suite": SUITE,
            "report": sha(files[label + ".xml"]),
        }
        if (
            expected.project_id != worker.project_id
            or expected.organization_id != worker.organization_id
            or expected.evidence_manifest_digest != digest(manifest)
            or expected.source.snapshot_digest != "sha256:" + artifact
            or status["qa_claim"] != verdict
            or datetime.fromisoformat(record.execution_started_at) < previous
        ):
            raise ValueError(
                "QA run does not bind the tested package, report or outcome"
            )
        previous = datetime.fromisoformat(record.issued_at)
    if (
        previous.timestamp() > decision["issued"]
        or datetime.now(UTC).timestamp() >= decision["expires"]
    ):
        raise ValueError("QA signature outside verification window")
    return {**result, "qa_receipt_consistency": "matched"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--pins", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(encode(verify(args.folder, parse(read(args.pins).decode()))))
    except (
        InvalidSignature,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        OSError,
        OverflowError,
        RecursionError,
    ):
        print(
            encode(
                {
                    "qa_receipt_consistency": "rejected",
                    "execution_allowed": False,
                    "production_qualified": False,
                }
            )
        )
        raise SystemExit(8) from None
