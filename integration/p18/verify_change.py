"""Offline intake only. Operator-supplied expectations must be independently authenticated."""

import argparse
import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from workflo_schema.contracts.receipt import SignedReceiptV5, decode_dsse_payload

from integration.lambda_package import package_candidate
from integration.tier_stage import BASE, RED, SUITE
from nexus.audit import parse
from nexus.canonical import encode
from nexus.isolation import Expectations, inspect_receipt, read
from nexus.tier_reports import check


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(folder, pins, now):
    def get(name):
        return read(folder / name)

    def signed(data, key):
        document = parse(data.decode())
        signature = bytes.fromhex(document.pop("signature"))
        Ed25519PublicKey.from_public_bytes(key).verify(
            signature, encode(document).encode()
        )
        return document

    expected = Expectations.model_validate(pins["worker"])
    keys = [
        bytes.fromhex(x)
        for x in [expected.public_hex, pins["release_key"], pins["qa_key"]]
    ]
    if len(set(keys)) != 3:
        raise ValueError("Separate release, worker and QA keys required")
    if (
        not all(type(pins[k]) is int for k in ("gate_expires", "grant_expires"))
        or not all(
            isinstance(pins[k], str) and pins[k].strip() for k in ("tenant", "mission")
        )
        or not all(
            re.fullmatch(r"sha256:[a-f0-9]{64}", pins[k])
            for k in ("qualification", "grant_digest")
        )
    ):
        raise ValueError("Incomplete operator pins")
    gate_raw = get("gate.json")
    gate = signed(gate_raw, keys[1])
    if gate != {
        "purpose": "nexus.gate-b.v1",
        "host": expected.host,
        "qualification": pins["qualification"],
        "verdict": "approved",
        "runtime": expected.runtime_image_digest,
        "kernel": expected.guest_kernel_digest,
        "rootfs": expected.guest_rootfs_digest,
        "expires": pins["gate_expires"],
    }:
        raise ValueError("Gate mismatch")
    if not now.timestamp() < gate["expires"]:
        raise ValueError("Gate expired")
    worker = get("worker.json")
    checked = inspect_receipt(worker, expected, now)
    issued_by_worker = decode_dsse_payload(
        SignedReceiptV5.model_validate(parse(worker.decode())).envelope
    ).issued_at
    if expected.source.commit != RED:
        raise ValueError("Wrong input revision")
    source = get("candidate.py")
    artifact = get("candidate.zip")
    if not source or sha(source) == BASE or package_candidate(source) != artifact:
        raise ValueError("Candidate artifact mismatch")
    before, after = get("before.xml"), get("after.xml")
    check(before, original=True)
    check(after, original=False)
    scope = {
        "mission": pins["mission"],
        "tenant": pins["tenant"],
        "project": expected.project_id,
        "grant": pins["grant_digest"],
        "gate": sha(gate_raw),
        "worker": sha(worker),
        "source": RED,
        "base": BASE,
        "candidate": sha(source),
        "artifact": sha(artifact),
        "suite": SUITE,
    }
    change = signed(get("change.json"), keys[0])
    if change != {"purpose": "nexus.change.v1", **scope}:
        raise ValueError("Worker output binding mismatch")
    qa = signed(get("qa.json"), keys[2])
    issued, expires = qa["issued"], qa["expires"]
    if (
        type(issued) is not int
        or type(expires) is not int
        or not datetime.fromisoformat(issued_by_worker).timestamp()
        <= issued
        <= now.timestamp()
        < expires
        <= min(
            pins["grant_expires"],
            gate["expires"],
            datetime.fromisoformat(expected.deadline).timestamp(),
        )
        or qa
        != {
            "purpose": "nexus.tier-qa.v1",
            **scope,
            "before": sha(before),
            "after": sha(after),
            "issued": issued,
            "expires": expires,
        }
    ):
        raise ValueError("QA binding or lifetime mismatch")
    return {
        "receipt_consistency": "matched",
        "worker_payload": checked["payload_digest"],
        "artifact": scope["artifact"],
        "execution_allowed": False,
        "production_qualified": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--pins", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = verify(args.folder, parse(read(args.pins).decode()), datetime.now(UTC))
    except (
        InvalidSignature,
        ValueError,
        OSError,
        KeyError,
        TypeError,
        AttributeError,
        OverflowError,
        RecursionError,
    ):
        print(
            encode(
                {
                    "receipt_consistency": "rejected",
                    "execution_allowed": False,
                    "production_qualified": False,
                }
            )
        )
        raise SystemExit(8) from None
    print(encode(result))
