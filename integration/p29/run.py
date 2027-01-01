"""Offline public-snapshot evaluator. One resident model per ten-case group."""

import hashlib
import json
import os
import queue
import subprocess
import sys
import sysconfig
import tempfile
import threading
import time
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from workflo_worker_host.repair_model import MODELS
from workflo_worker_host.symbol_repair import apply, build

from integration.p27.prepare import snapshot
from nexus.canonical import digest, encode


def signed(body, key):
    return {
        "body": body,
        "public": key.public_key().public_bytes_raw().hex(),
        "signature": key.sign(encode(body).encode()).hex(),
    }


def session(runtime, weights, size, logs, profile):
    root = Path(os.environ["WORKFLO_ROOT"]).resolve()
    worker = root / "worker/src"
    schema = root / "packages/workflo-schema/src"
    dependencies = sysconfig.get_path("purelib")
    cmd = [
        str(runtime.absolute()),
        "-IB",
        "-c",
        f"import sys,runpy;sys.path[:0]=[{str(worker)!r},{str(schema)!r}];sys.path.append({dependencies!r});runpy.run_module('workflo_worker_host.repair_model',run_name='__main__')",
        str(weights.resolve()),
        size,
        profile,
    ]
    return subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=logs,
        text=True,
        bufsize=1,
        cwd=tempfile.gettempdir(),
        env={
            "OMP_NUM_THREADS": ("6" if size == "7B" else "3")
            if profile == "compact"
            else ("3" if size == "7B" else "7"),
            "OPENBLAS_NUM_THREADS": "1",
        },
    )


def read_result(process, timeout=240):
    events = queue.Queue()

    def reader():
        try:
            events.put(process.stdout.readline(120000))
        except OSError as exc:
            events.put(exc)

    worker = threading.Thread(target=reader, daemon=True)
    worker.start()
    try:
        value = events.get(timeout=timeout)
    except queue.Empty:
        process.kill()
        process.wait(timeout=15)
        raise TimeoutError("model wall deadline") from None
    if isinstance(value, Exception):
        raise value
    if not value:
        raise RuntimeError(f"model process exited: {process.poll()}")
    return json.loads(value)


def run(root, weights, out, size, profile="full", requested_group=None):
    requested_group = requested_group or size
    if requested_group != size and not (
        requested_group == "7B" and size == "3B" and profile == "compact"
    ):
        raise ValueError("unsupported fallback")
    if profile not in {"full", "compact"}:
        raise ValueError("profile")
    if os.geteuid() == 0:
        raise PermissionError("non-root")
    out.mkdir(mode=0o700, exist_ok=True)
    cases = [
        c
        for c in json.loads((root / "cases.json").read_text())
        if c["model"] == requested_group
    ]
    if len(cases) != 10:
        raise ValueError("cohort")
    key = Ed25519PrivateKey.generate()
    process = None
    with (out.parent / f"{size}.log").open("a") as logs:
        try:
            for case in cases:
                dest = out / (case["id"] + ".json")
                if dest.exists():
                    if profile != "compact":
                        raise ValueError("already sealed")
                    existing = json.loads(dest.read_text())
                    Ed25519PublicKey.from_public_bytes(
                        bytes.fromhex(existing["public"])
                    ).verify(
                        bytes.fromhex(existing["signature"]),
                        encode(existing["body"]).encode(),
                    )
                    if (
                        existing["body"]["case"] != case
                        or existing["body"]["mode"] != "shadow"
                        or existing["body"]["execution_allowed"] is not False
                    ):
                        raise ValueError("existing receipt scope")
                    continue
                body = {
                    "case": case,
                    "mode": "shadow",
                    "execution_allowed": False,
                    "model": MODELS[size],
                    "actual_model": size,
                    "selected": [],
                    "profile": profile,
                }
                started = time.monotonic()
                try:
                    files = snapshot(root, case)
                    body["snapshot"] = digest(files)
                    indexed = build(files, case["ticket"])
                    body["ranked"] = [
                        {k: v for k, v in d.items() if k not in ("text", "context")}
                        for d in indexed["pool"]
                    ]
                    body["index"] = {k: v for k, v in indexed.items() if k != "pool"}
                    payload = {
                        "ticket": case["ticket"],
                        "index": indexed,
                        "profile": profile,
                    }
                    grant = {
                        "mode": "shadow",
                        "execution_allowed": False,
                        "model": size,
                        "scope": digest(case),
                        "expires": int(time.time()) + (605 if size == "7B" else 245),
                        "context": hashlib.sha256(
                            json.dumps(payload, sort_keys=True).encode()
                        ).hexdigest(),
                    }
                    if process is None or process.poll() is not None:
                        if process is not None:
                            process.wait()
                        process = session(
                            root / "runtime/bin/python", weights, size, logs, profile
                        )
                    process.stdin.write(
                        json.dumps({"grant": grant, "payload": payload}) + "\n"
                    )
                    process.stdin.flush()
                    result = read_result(process, timeout=600 if size == "7B" else 240)
                    if "error" in result:
                        raise ValueError("inference: " + result["error"])
                    if (
                        result["scope"] != grant["scope"]
                        or result["context"] != grant["context"]
                    ):
                        raise ValueError("response scope")
                    body.update(
                        selected=result["selected"],
                        calls=result["records"],
                        proposed_edits=result["edits"],
                    )
                    try:
                        patch = apply(
                            files,
                            [
                                d
                                for d in indexed["pool"]
                                if d["id"] in result["selected"]
                            ],
                            result["edits"],
                        )
                        body.update(outcome="PROPOSED", patch=patch)
                    except (ValueError, SyntaxError, TypeError) as exc:
                        body.update(outcome="REJECTED", reason=str(exc)[:160])
                except Exception as exc:  # noqa: BLE001
                    body.update(
                        outcome="BLOCKED",
                        reason=f"{type(exc).__name__}: {str(exc)[:160]}",
                    )
                    if process is not None:
                        if process.poll() is None:
                            process.kill()
                        process.wait(timeout=15)
                        process = None
                body["elapsed_ms"] = round((time.monotonic() - started) * 1000)
                with dest.open("x") as f:
                    f.write(encode(signed(body, key)) + "\n")
                print(
                    case["id"],
                    size,
                    body["outcome"],
                    body.get("reason", ""),
                    body["elapsed_ms"],
                    flush=True,
                )
        finally:
            if process is not None:
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=15)


if __name__ == "__main__":
    run(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        Path(sys.argv[3]),
        sys.argv[4],
        sys.argv[5] if len(sys.argv) >= 6 else "full",
        sys.argv[6] if len(sys.argv) == 7 else None,
    )
