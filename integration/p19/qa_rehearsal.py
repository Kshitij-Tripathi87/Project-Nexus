"""Non-root, pinned synthetic regression. Never execute arbitrary candidates here."""

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from integration.lambda_package import package_candidate
from integration.tier_stage import BASE, FIX, GREEN, RED, SUITE, pinned
from nexus.canonical import encode
from nexus.tier_reports import check

ENTRY = "16bb8a7adae50ecb5d2d57883286ab94e08e92eb6a1f1c2a9b127d11341caf99"
DOMAIN = b"nexus.p19.historical.qa.v1\x00"


def digest(b):
    return hashlib.sha256(b).hexdigest()


def inputs():
    return {
        "before.zip": package_candidate(pinned(RED, "tier.py", BASE)),
        "after.zip": package_candidate(pinned(GREEN, "tier.py", FIX)),
        "test_tier.py": pinned(RED, "tests/test_tier.py", SUITE),
    }


def run_case(package, suite, original):
    # Read the named members in memory. No extractall or execution before pin checks.
    with zipfile.ZipFile(io.BytesIO(package)) as archive:
        if archive.namelist() != ["lambda_entry.py", "tier.py"]:
            raise ValueError("unexpected package layout")
        source = archive.read("tier.py")
        if (
            digest(archive.read("lambda_entry.py")) != ENTRY
            or digest(source) != (BASE if original else FIX)
            or package_candidate(source) != package
            or digest(suite) != SUITE
        ):
            raise ValueError("unapproved input")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "tier.py").write_bytes(source)
        (root / "test_tier.py").write_bytes(suite)
        # Fresh interpreter. No inherited site plugins, parent conftest, credentials or keys.
        cmd = [
            sys.executable,
            "-IB",
            "-c",
            "import pytest,sys; sys.path.insert(0,'.'); sys.exit(pytest.main(sys.argv[1:]))",
            "-q",
            "--noconftest",
            "-c",
            "/dev/null",
            "-p",
            "no:cacheprovider",
            "--junitxml=result.xml",
            "test_tier.py",
        ]
        rc = subprocess.run(
            cmd,
            cwd=root,
            check=False,
            env={"PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "HOME": tmp},
            timeout=30,
            stdin=subprocess.DEVNULL,
            capture_output=True,
        ).returncode
        if rc != int(original):
            raise RuntimeError(f"unexpected pytest return code {rc}")
        data = (root / "result.xml").read_bytes()
        data = re.sub(rb' hostname="[^"]*"', b' hostname="redacted"', data)
        data = re.sub(rb"[ \t]+\n", b"\n", data)
        check(data, original=original)
        return data


def statement(files):
    return {
        "purpose": "historical-qa-only",
        "before": RED,
        "after": GREEN,
        "suite": SUITE,
        "sha256": {k: digest(v) for k, v in files.items()},
        "execution_allowed": False,
        "production_qualified": False,
    }


def verify(out, key, archived=False):
    files = inputs()
    for name in files:
        if not archived and files[name] != (out / name).read_bytes():
            raise ValueError("package or suite mismatch")
    for label in ["before", "after"]:
        name = label + ".xml"
        files[name] = (out / name).read_bytes()
        check(files[name], original=label == "before")
    raw = (out / "receipt.json").read_bytes()
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
        bytes.fromhex((out / "signature.hex").read_text()), DOMAIN + raw
    )
    doc = json.loads(raw)
    if (
        raw
        != encode(
            {**statement(files), "issued": doc["issued"], "uid": doc["uid"]}
        ).encode()
        or doc["uid"] <= 0
    ):
        raise ValueError("unexpected statement")
    return doc


def rehearse(out):
    if os.geteuid() == 0:
        raise PermissionError("run as a non-root QA user")
    out.mkdir(mode=0o700)
    files = inputs()
    for label in ["before", "after"]:
        files[label + ".xml"] = run_case(
            files[label + ".zip"], files["test_tier.py"], label == "before"
        )
    for name, value in files.items():
        (out / name).write_bytes(value)
    # No private key exists until both interpreters have exited.
    key = Ed25519PrivateKey.generate()
    receipt = encode(
        {**statement(files), "issued": int(time.time()), "uid": os.geteuid()}
    ).encode()
    (out / "receipt.json").write_bytes(receipt)
    (out / "signature.hex").write_text(key.sign(DOMAIN + receipt).hex())
    print(key.public_key().public_bytes_raw().hex())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--verify-key")
    parser.add_argument(
        "--archive",
        action="store_true",
        help="Rebuild the two pinned packages and test file from Git for receipt verification",
    )
    a = parser.parse_args()
    if a.archive and not a.verify_key:
        parser.error("archive mode requires --verify-key")
    if a.verify_key:
        print(encode(verify(a.directory, a.verify_key, a.archive)))
    else:
        rehearse(a.directory)
