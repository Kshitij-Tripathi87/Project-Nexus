"""Single-use local observer. No API tokens, builder key or expected digest."""

import hashlib
import json
import sys
import time
from pathlib import Path

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def encode(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def measure(root):
    manifest = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Unexpected symlink")
        if path.is_file():
            manifest[path.relative_to(root).as_posix()] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    if "main.py" not in manifest:
        raise ValueError("Missing entry point")
    return "sha256:" + hashlib.sha256(encode(manifest)).hexdigest()


def main():
    key = Ed25519PrivateKey.generate()
    print(key.public_key().public_bytes_raw().hex(), flush=True)
    subject = json.loads(sys.stdin.readline(65536))
    root = Path(sys.argv[1])
    port = int(sys.argv[2])
    before = measure(root)
    r = httpx.get(
        f"http://127.0.0.1:{port}/v1/health",
        timeout=4,
        trust_env=False,
        follow_redirects=False,
    )
    if (
        r.status_code != 200
        or r.json() != {"status": "ok", "service": "control-plane"}
        or measure(root) != before
    ):
        raise ValueError("Unhealthy or changing runtime")
    fields = {
        "subject": "runtime",
        "digest": before,
        "timestamp": int(time.time()),
        "deployment": "loopback." + subject["binding"],
        "healthy": True,
    }
    print(
        json.dumps(
            {**fields, "signature": key.sign(encode({**subject, **fields})).hex()}
        )
    )


if __name__ == "__main__":
    main()
