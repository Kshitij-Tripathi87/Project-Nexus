"""Offline Workflo v5 consistency check. No execution, policy issuance or mission transitions."""

import argparse
import base64
import json
from datetime import UTC, datetime
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import BaseModel, Field
from workflo_schema.contracts.canonical import sha256_digest
from workflo_schema.contracts.common import (
    SCHEMA_VERSION,
    CanonicalTimestamp,
    DigestString,
    IdString,
)
from workflo_schema.contracts.constants import DSSE_PAYLOAD_TYPE, EVIDENCE_CHAIN_VERSION
from workflo_schema.contracts.events import ProducerComponent
from workflo_schema.contracts.receipt import (
    RuntimeType,
    SignedReceiptV5,
    SourceProvenanceV1,
    TeardownVerificationV1,
    decode_dsse_payload,
    encode_dsse_payload,
)

from nexus.audit import parse

LIMIT = 1_100_000


class Expectations(BaseModel, frozen=True, extra="forbid"):
    """Operator pins from independent scheduling, release and evidence records."""

    organization_id: IdString
    project_id: IdString
    run_id: IdString
    attempt_id: IdString
    sandbox_id: IdString
    receipt_id: IdString
    source: SourceProvenanceV1
    execution_policy_digest: DigestString
    runtime_image_digest: DigestString
    guest_kernel_digest: DigestString
    guest_rootfs_digest: DigestString
    evidence_manifest_digest: DigestString
    evidence_ledger_root: DigestString
    signer_id: IdString
    key_id: IdString
    public_hex: str = Field(pattern="^[0-9a-f]{64}$")
    host: IdString
    start: CanonicalTimestamp
    deadline: CanonicalTimestamp


def inspect_receipt(raw: bytes, expected: Expectations, now: datetime) -> dict:
    if not raw or len(raw) > LIMIT or not now.tzinfo:
        raise ValueError("Invalid input")
    envelope = SignedReceiptV5.model_validate(parse(raw.decode("utf-8"))).envelope
    if len(envelope.signatures) != 1 or envelope.signatures[0].keyid != expected.key_id:
        raise ValueError("Unexpected signing identity")
    key = bytes.fromhex(expected.public_hex)
    kind = DSSE_PAYLOAD_TYPE.encode("ascii")
    data = base64.b64decode(envelope.payload, validate=True)
    signature = base64.b64decode(envelope.signatures[0].sig, validate=True)
    # Workflo v5 signs DSSE pre-authentication encoding of canonical payload bytes.
    message = b"DSSEv1 %d %s %d %s" % (len(kind), kind, len(data), data)
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(signature, message)
    except InvalidSignature:
        raise ValueError("Signature rejected") from None
    p = decode_dsse_payload(envelope)
    if (
        p.schema_version != SCHEMA_VERSION
        or p.outcome.schema_version != SCHEMA_VERSION
        or p.evidence_chain_version != EVIDENCE_CHAIN_VERSION
        or encode_dsse_payload(p) != envelope.payload
    ):
        raise ValueError("Unsupported or noncanonical payload")
    signer = p.signer_identity
    if (
        signer.provider not in {"kms", "hsm"}
        or signer.signer_id != expected.signer_id
        or signer.key_id != expected.key_id
        or signer.public_key_fingerprint != sha256_digest(key)
    ):
        raise ValueError("Untrusted signer")
    if len(p.source.commit) not in {40, 64} or any(
        getattr(p, k) != getattr(expected, k)
        for k in (
            "organization_id",
            "project_id",
            "run_id",
            "attempt_id",
            "sandbox_id",
            "receipt_id",
            "source",
            "execution_policy_digest",
            "evidence_manifest_digest",
            "evidence_ledger_root",
        )
    ):
        raise ValueError("Binding mismatch")
    if p.runtime.runtime_type != RuntimeType.MICROVM or any(
        getattr(p.runtime, k) != getattr(expected, k)
        for k in ("runtime_image_digest", "guest_kernel_digest", "guest_rootfs_digest")
    ):
        raise ValueError("Runtime mismatch")
    td = p.teardown_verification
    if (
        not isinstance(td, TeardownVerificationV1)
        or not td.all_passed()
        or td.verifier.component != ProducerComponent.HOST_WORKER
        or td.verifier.instance_id != expected.host
        or not p.outcome.is_clean_success()
    ):
        raise ValueError("Missing independent host cleanup or incomplete execution")
    start, began, completed, checked, issued, deadline = map(
        datetime.fromisoformat,
        (
            expected.start,
            p.execution_started_at,
            p.execution_completed_at,
            td.observed_at,
            p.issued_at,
            expected.deadline,
        ),
    )
    if not start <= began <= completed <= checked <= issued <= now < deadline:
        raise ValueError("Outside expected observation window")
    return {
        "receipt_consistency": "pass",
        "payload_digest": p.payload_digest(),
        "qa_claim": p.outcome.qa_verdict.value,
        "production_qualified": False,
    }


def read(path: Path) -> bytes:
    with path.open("rb") as f:
        raw = f.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("Input too large")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--expectations", type=Path, required=True)
    args = parser.parse_args()
    try:
        expected = Expectations.model_validate(
            parse(read(args.expectations).decode("utf-8"))
        )
        result = inspect_receipt(read(args.receipt), expected, datetime.now(UTC))
    except (OSError, ValueError, RecursionError, OverflowError):
        print(
            json.dumps(
                {"receipt_consistency": "rejected", "production_qualified": False}
            )
        )
        return 8
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
