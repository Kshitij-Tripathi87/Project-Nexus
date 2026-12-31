"""Detached, short-lived staging receipts. This module has no signing or AWS access."""

import os
import re
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from nexus.audit import parse
from nexus.canonical import digest, encode

TTL = 180


def subject(facts):
    return digest(
        [
            "nexus.stage.v1",
            facts["identity"],
            facts["delivery_digest"],
            facts["inspection_digest"],
            facts["regression"],
        ]
    )


def validate(receipt, pin, expected, now, excluded):
    key = bytes.fromhex(pin)
    if key in [bytes.fromhex(x) for x in excluded if x]:
        raise ValueError("Observer key reused")
    body = {k: v for k, v in receipt.items() if k != "signature"}
    Ed25519PublicKey.from_public_bytes(key).verify(
        bytes.fromhex(receipt["signature"]), encode(body).encode()
    )
    stamp = body["observed"]
    if (
        body["subject"] != expected
        or body["purpose"] != "nexus.stage.v1"
        or type(stamp) is not int
        or body["result"] not in ("matched", "drift", "unavailable")
        or (
            body["result"] == "matched"
            and not re.fullmatch("[a-f0-9]{64}", body["report"])
        )
        or type(body["generation"]) is not str
        or len(body["generation"]) != 32
    ):
        raise ValueError("Invalid observer scope")
    if not stamp <= now < stamp + TTL:
        return {"state": "expired"}
    return {
        "state": body["result"],
        "expires": stamp + TTL,
        "receipt": receipt,
        "binding": digest([pin, expected, body["generation"]]),
    }


def assess(cfg, facts, now):
    expected = subject(facts)
    try:
        folder = Path(os.environ["NEXUS_STAGE_FEED"])
        pin = Path(os.environ["NEXUS_STAGE_PIN"]).read_text().strip()
        path = folder / (expected.split(":")[1] + ".json")
        if path.stat().st_size > 8192:
            raise ValueError("Oversized receipt")
        g = cfg.github
        return validate(
            parse(path.read_text()),
            pin,
            expected,
            now,
            [g.qa_key, g.observer, g.builder, cfg.dispatch_public_hex],
        )
    except (KeyError, OSError):
        return {"state": "unavailable"}
    except (ValueError, TypeError, AttributeError, InvalidSignature, RecursionError):
        return {"state": "invalid"}
