"""Detached, short-lived staging receipts. This module has no signing or AWS access."""

import os
import re
import sqlite3
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from nexus.audit import parse
from nexus.canonical import digest, encode
from nexus.stage_sequence import accept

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
    body = {k: v for k, v in receipt.items() if k != "signature"}
    sig = bytes.fromhex(receipt["signature"])
    message = encode(body).encode()
    if pin.startswith("{"):
        trust = parse(pin)
        key = serialization.load_der_public_key(bytes.fromhex(trust["der"]))
        if (
            not isinstance(key, ec.EllipticCurvePublicKey)
            or not isinstance(key.curve, ec.SECP256R1)
            or body["target"] != trust["target"]
            or body["key"] != trust["key"]
            or body["package"] != trust["package"]
            or type(body["sequence"]) is not int
            or not 0 < body["sequence"] < 2**63
        ):
            raise ValueError("Unexpected observer or target")
        key.verify(sig, message, ec.ECDSA(hashes.SHA256()))
        purpose = "nexus.stage.kms.v1"
    else:
        raw = bytes.fromhex(pin)
        if raw in [bytes.fromhex(x) for x in excluded if x]:
            raise ValueError("Observer key reused")
        Ed25519PublicKey.from_public_bytes(raw).verify(sig, message)
        purpose = "nexus.stage.v1"
    stamp = body["observed"]
    if (
        body["subject"] != expected
        or body["purpose"] != purpose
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
        receipt = parse(path.read_text())
        guard = validate(
            receipt,
            pin,
            expected,
            now,
            [g.qa_key, g.observer, g.builder, cfg.dispatch_public_hex],
        )
        if pin.startswith("{") and "receipt" in guard:
            stage = facts["regression"]["routing"]["external"]
            if (
                stage["package_digest"] != receipt["package"]
                or not receipt["target"].endswith(
                    ":function:" + stage["function"] + ":" + stage["version"]
                )
                or receipt["target"].split(":")[3] != stage["region"]
            ):
                raise ValueError("Mission artifact mismatch")
            guard["window"] = accept(
                os.environ["NEXUS_STAGE_LEDGER"], receipt, now=now, ttl=TTL
            )
        return guard
    except (KeyError, OSError, sqlite3.Error):
        return {"state": "unavailable"}
    except (ValueError, TypeError, AttributeError, InvalidSignature, RecursionError):
        return {"state": "invalid"}
