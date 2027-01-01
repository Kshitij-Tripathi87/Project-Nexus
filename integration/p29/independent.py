"""Independent offline candidate audit. No Workflo imports or execution.

An externally supplied public key authenticates the proposal relative to its
committed evidence. Compilation does not establish behavioral correctness.
"""

import ast
import hashlib
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from integration.p27.prepare import snapshot
from nexus.canonical import digest, encode


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def audit(files, case, doc, expected_key):
    if doc["public"] != expected_key:
        raise ValueError("untrusted proposal key")
    body = doc["body"]
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(expected_key)).verify(
        bytes.fromhex(doc["signature"]), encode(body).encode()
    )
    if (
        body["case"] != case
        or body["mode"] != "shadow"
        or body["execution_allowed"] is not False
        or body.get("snapshot") != digest(files)
    ):
        raise ValueError("proposal binding")
    ranked = body.get("ranked", [])
    by_id = {d["id"]: d for d in ranked}
    if len(ranked) != len(by_id) or len(ranked) > 48:
        raise ValueError("anchor count")
    chosen = body.get("selected", [])
    if (
        len(chosen) > 3
        or len(chosen) != len(set(chosen))
        or any(i not in by_id for i in chosen)
    ):
        raise ValueError("selected anchors")
    if chosen:
        initial = body["index"]["initial"]
        if chosen[0] not in initial or not set(chosen) <= {
            chosen[0],
            initial[0],
            *body["index"]["related"][str(chosen[0])],
        }:
            raise ValueError("exploration binding")
    anchors = set()
    for i in chosen:
        a = by_id[i]
        path = a["path"]
        src = files[path]
        lines = src.split("\n")
        start, end = a["start"], a["end"]
        if (
            not 1 <= start <= end <= len(lines)
            or end - start > 7
            or a["base"] != sha(src)
            or a["anchor"] != sha("\n".join(lines[start - 1 : end]))
        ):
            raise ValueError("anchor binding")
        anchors.add((path, start, end))
    report = {
        "case": case["id"],
        "proposal": digest(doc),
        "snapshot": digest(files),
        "mode": "shadow",
        "execution_allowed": False,
        "static": "NOT_RUN",
        "behavioral": "BLOCKED_GATE_B",
        "artifacts": {},
    }
    if body["outcome"] != "PROPOSED":
        if body.get("patch") or body["outcome"] not in {"BLOCKED", "REJECTED"}:
            raise ValueError("invalid outcome")
        return report
    patches = body["patch"]
    if not 1 <= len(patches) <= 2 or len({p["path"] for p in patches}) != len(patches):
        raise ValueError("patch count")
    total = 0
    edit_count = 0
    candidate_files = dict(files)
    for patch in patches:
        path = patch["path"]
        source = files[path]
        if patch["base"] != sha(source):
            raise ValueError("base digest")
        lines = source.split("\n")
        original = lines[:]
        last = len(lines) + 1
        for edit in sorted(patch["edits"], key=lambda e: e["start"], reverse=True):
            a, b, new = edit["start"], edit["end"], edit["new"]
            if (
                (path, a, b) not in anchors
                or b >= last
                or not new.strip()
                or new.count("\n") > 7
            ):
                raise ValueError("out of scope or overlapping patch")
            edit_count += 1
            total += len("\n".join(original[a - 1 : b]).encode()) + len(new.encode())
            lines[a - 1 : b] = new.split("\n")
            last = a
        candidate = "\n".join(lines)
        if patch["candidate"] != sha(candidate):
            raise ValueError("candidate hash")
        compile(candidate, "<offline candidate>", "exec", dont_inherit=True)
        if ast.dump(ast.parse(source)) == ast.dump(ast.parse(candidate)):
            raise ValueError("no semantic AST change")
        report["artifacts"][path] = sha(candidate)
        candidate_files[path] = candidate
    if not 1 <= edit_count <= 2 or total > 2400:
        raise ValueError("patch limits")
    report["static"] = "PASS"
    report["candidate_snapshot"] = digest(candidate_files)
    return report


def run(root, folder, out):
    cases = json.loads((folder / "cases.json").read_text())
    pins = json.loads((folder / "worker-keys.json").read_text())
    roster = json.loads((folder / "run-state.json").read_text())
    if set(pins) != set(roster["completed"]):
        raise ValueError("audit roster")
    key = Ed25519PrivateKey.generate()
    out.mkdir(mode=0o700, exist_ok=True)
    (out / "qa-public.hex").write_text(key.public_key().public_bytes_raw().hex() + "\n")
    for case in cases:
        if case["id"] not in pins:
            continue
        doc = json.loads((folder / (case["id"] + ".json")).read_text())
        try:
            body = audit(snapshot(root, case), case, doc, pins[case["id"]])
        except Exception as exc:  # noqa: BLE001
            body = {
                "case": case["id"],
                "proposal": digest(doc),
                "mode": "shadow",
                "execution_allowed": False,
                "static": "FAIL",
                "behavioral": "BLOCKED_GATE_B",
                "reason": type(exc).__name__ + ": " + str(exc)[:120],
            }
        receipt = {"body": body, "signature": key.sign(encode(body).encode()).hex()}
        with (out / (case["id"] + ".json")).open("x") as f:
            f.write(encode(receipt) + "\n")
        print(case["id"], body["static"], body.get("reason", ""), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
