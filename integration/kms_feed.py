"""Refresh one mission receipt from a pinned observer. No permission to sign."""

import argparse
import json
import os
import re
import tempfile
import time
from pathlib import Path

from nexus.stage_guard import validate


def verify_for_publish(receipt, pin, expected):
    now = time.time()
    gate = validate(receipt, pin, expected, now, [])
    lead = receipt["observed"] - now
    if gate["state"] == "expired" and 0 < lead <= 5:
        # Wait for the signed validity window to open. Never expand that window.
        time.sleep(lead + 0.1)
        gate = validate(receipt, pin, expected, time.time(), [])
    return gate


def main():
    import boto3
    from botocore.config import Config
    from botocore.exceptions import BotoCoreError, ClientError
    from cryptography.exceptions import InvalidSignature

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mailbox", type=Path)
    p.add_argument("--once", action="store_true")
    p.add_argument("--trust", type=Path)
    p.add_argument("--subject-file", type=Path)
    args = p.parse_args()
    root = args.mailbox
    client = boto3.client(
        "lambda",
        region_name="ap-south-1",
        config=Config(
            connect_timeout=5, read_timeout=50, retries={"total_max_attempts": 1}
        ),
    )
    while True:
        try:
            expected = (args.subject_file or root / "challenge").read_text().strip()
            if not re.fullmatch("sha256:[0-9a-f]{64}", expected):
                raise ValueError("Bad scope")
            pin = (args.trust or root / "trust.json").read_text().strip()
            if not pin.startswith("{"):
                raise ValueError("KMS trust required")
            result = client.invoke(
                FunctionName="nexus-p16-observer",
                Qualifier="1",
                Payload=json.dumps({"subject": expected}).encode(),
            )
            if result.get("FunctionError") or result["ExecutedVersion"] != "1":
                raise ValueError("Observer failed")
            receipt = json.loads(result["Payload"].read(8192))
            gate = verify_for_publish(receipt, pin, expected)
            if "receipt" not in gate:
                raise ValueError("Expired")
            with tempfile.NamedTemporaryFile(mode="w", dir=root, delete=False) as tmp:
                json.dump(receipt, tmp)
                if args.trust:
                    os.fchmod(tmp.fileno(), 0o640)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp.name, root / (expected.split(":")[1] + ".json"))
            print(
                "mission",
                expected[:19],
                gate["state"],
                receipt["sequence"],
                gate["expires"],
                flush=True,
            )
            ok = gate["state"] == "matched"
        except (
            OSError,
            ValueError,
            KeyError,
            InvalidSignature,
            BotoCoreError,
            ClientError,
        ):
            print("Observer unavailable", flush=True)
            ok = False
        if args.once:
            return int(not ok)
        time.sleep(60)


if __name__ == "__main__":
    raise SystemExit(main())
