"""Canonical encoding shared by Nexus v1 signatures and content digests."""
import json
from hashlib import sha256


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return "sha256:" + sha256(encode(value).encode()).hexdigest()


def sign(body, key):
    return {**body, "signature": key.sign(encode(body).encode()).hex()}
