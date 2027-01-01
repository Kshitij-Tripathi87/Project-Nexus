"""Seal actual completed receipt files before the reference manifest is admitted."""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from nexus.canonical import encode


def seal(source, out, incomplete_reason=None):
    cases = json.loads((out / "cases.json").read_text())
    ids = {c["id"]: c for c in cases}
    if (
        len(ids) != 20
        or (out / "withheld.json").exists()
        or (out / "run-state.json").exists()
    ):
        raise ValueError("cohort or evidence already sealed")
    keys = {}
    docs = {}
    for p in source.glob("*.json"):
        cid = p.stem
        doc = json.loads(p.read_text())
        body = doc["body"]
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(doc["public"])).verify(
            bytes.fromhex(doc["signature"]), encode(body).encode()
        )
        if (
            body["case"] != ids[cid]
            or body["mode"] != "shadow"
            or body["execution_allowed"] is not False
        ):
            raise ValueError("receipt scope")
        keys[cid] = doc["public"]
        docs[cid] = doc
    missing = set(ids) - set(keys)
    if missing and not incomplete_reason:
        raise ValueError("missing cases require an explicit cutoff reason")
    for cid, doc in docs.items():
        with (out / (cid + ".json")).open("x") as f:
            f.write(encode(doc) + "\n")
    (out / "worker-keys.json").write_text(encode(keys) + "\n")
    (out / "run-state.json").write_text(
        encode(
            {
                "completed": sorted(keys),
                "not_run": {cid: incomplete_reason for cid in sorted(missing)},
                "sealed_at": datetime.now(UTC).isoformat(),
                "reference_access": False,
            }
        )
        + "\n"
    )
    print(f"sealed {len(keys)} actual receipt files; {len(missing)} not-run")


if __name__ == "__main__":
    seal(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        sys.argv[3] if len(sys.argv) == 4 else None,
    )
