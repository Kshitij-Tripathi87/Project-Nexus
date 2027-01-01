"""Run only the pinned, first-party support-tier demonstration on loopback."""

import hashlib
import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from xml.etree import ElementTree as ET

import httpx

RED = "536d75d61c02e24ad117d5c2a4fbf06f2325599dc226a2d4ff5d2a94f6f77a4c"
GREEN = "59f004f4fcde9de10f0945e3a05e0e963117a07dff1bfe01089151dcedd0a6f7"
BASE = "28c83587771566a8b5510c8d80d98cc950a9dd6a58446ab7a664108589383c8f"
FIX = "791c2cecaa97853bbb19d5b7ba9d577598abbfccf0b571b946e1b06d343d810f"
SUITE = "dc94e71a438594205621ea987690ca327c1ca16fdb630b53e90d26bbbae2cbfd"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(commit, name, expected):
    raw = subprocess.check_output(
        ["git", "show", f"{commit}:synthetic/support_tier/{name}"]
    )
    if sha(raw) != expected:
        raise ValueError("Unexpected application or test bytes")
    return raw


@contextmanager
def serve(app, expected):
    with subprocess.Popen(
        [sys.executable, "-IB", str(app)],
        cwd=app.parent,
        env={k: os.environ[k] for k in ("PATH", "SYSTEMROOT") if k in os.environ},
        stdout=subprocess.PIPE,
        text=True,
    ) as child:
        try:
            port = int(child.stdout.readline(16))
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=3
            ) as api:

                def check():
                    result = api.get("/health").raise_for_status().json()
                    if (
                        result
                        != {
                            "status": "ok",
                            "service": "support-tier",
                            "digest": "sha256:" + expected,
                        }
                        or sha(app.read_bytes()) != expected
                    ):
                        raise ValueError(
                            "Staged service differs from the tested artifact"
                        )

                check()
                yield api
                check()
        finally:
            child.terminate()
            child.wait(timeout=5)


def probe(tmp, out, commit, expected, label, prefix="p13"):
    from probe_engine import assurance as wf

    if (
        sha(Path(wf.__file__).read_bytes())
        != "16d875a8e27301cbed72acbdb0f5d811125761ffb1140dadec21d25e0b3eeaf0"
    ):
        raise ValueError("Workflo probe pin changed")
    workspace = tmp / label
    (workspace / "tests").mkdir(parents=True)
    app = workspace / "tier.py"
    app.write_bytes(pinned(commit, "tier.py", expected))
    (workspace / "tests/test_tier.py").write_bytes(
        pinned(commit, "tests/test_tier.py", SUITE)
    )
    report = tmp / (label + ".xml")
    code, _ = wf.run_independent_pytest(workspace, report)
    counts = wf.parse_junit_summary(report)
    xml = ET.parse(report)
    failures = [
        c.get("name") for c in xml.iter("testcase") if c.find("failure") is not None
    ]
    red = commit == RED
    if (code, counts["total_tests"], counts["failed"], counts["skipped"], failures) != (
        int(red),
        8,
        int(red),
        0,
        ["test_active_pro"] if red else [],
    ):
        raise ValueError(f"Unexpected Workflo result for {label}: {counts}")
    for node in xml.iter("testsuite"):
        node.attrib.pop("hostname", None)
    raw = ET.tostring(xml.getroot())
    (out / f"{prefix}-{label}.xml").write_bytes(raw)
    print("Workflo", label, counts, flush=True)
    return app, sha(raw)


def tier(api, plan="pro", status="active"):
    return api.get(f"/route/{plan}/{status}").raise_for_status().json()["support_tier"]


@contextmanager
def stage(tmp, out, prefix="p13"):
    before, red = probe(tmp, out, RED, BASE, "before", prefix)
    with serve(before, BASE) as api:
        rows = {"cus_" + str(i): tier(api) for i in range(101, 106)}
    if set(rows.values()) != {"standard"}:
        raise ValueError("Expected the active Pro defect")
    (tmp / "affected.json").write_text(json.dumps(rows))
    fixed, green = probe(tmp, out, GREEN, FIX, "after", prefix)
    app = tmp / "staging" / "tier.py"
    app.parent.mkdir()
    app.write_bytes(fixed.read_bytes())
    if sha(app.read_bytes()) != FIX:
        raise ValueError("Unexpected deployment bytes")
    with serve(app, FIX) as api:

        def verify():
            if (
                any(tier(api) != "priority" for _ in rows)
                or tier(api, "free") != "standard"
                or tier(api, status="cancelled") != "standard"
            ):
                raise ValueError("Deployed route failed")

        verify()
        yield {
            "base_commit": RED,
            "fixed_commit": GREEN,
            "before_digest": BASE,
            "staged_digest": FIX,
            "test_digest": SUITE,
            "before_report": red,
            "after_report": green,
            "failed_case": "test_active_pro",
            "passed": 8,
            "target": "loopback",
            "before": "standard",
            "after": "priority",
        }
        verify()
