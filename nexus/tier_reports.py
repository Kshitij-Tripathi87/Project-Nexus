"""Strict checks for the pinned eight-case synthetic suite, without running guest code."""

from xml.etree import ElementTree as ET

CASES = {
    "test_active_pro",
    "test_enterprise",
    "test_bad_input",
    *(
        f"test_standard[{case}]"
        for case in (
            "free-active",
            "pro-trial",
            "pro-cancelled",
            "enterprise-cancelled",
            "enterprise-trial",
        )
    ),
}


def check(raw: bytes, *, original: bool):
    if not raw or len(raw) > 1_100_000 or b"<!" in raw or b"\0" in raw:
        raise ValueError("Unsupported JUnit document")
    try:
        root = ET.fromstring(raw.decode("utf-8"))
    except ET.ParseError as exc:
        raise ValueError("Invalid JUnit") from exc
    if root.tag != "testsuites" or len(root) != 1 or root[0].tag != "testsuite":
        raise ValueError("Expected one suite")
    suite = root[0]
    counts = {
        "tests": "8",
        "errors": "0",
        "skipped": "0",
        "failures": str(int(original)),
    }
    if (
        any(suite.get(k) != v for k, v in counts.items())
        or len(suite) != 8
        or {c.get("name") for c in suite} != CASES
    ):
        raise ValueError("Unexpected case set or totals")
    for case in suite:
        if case.tag != "testcase" or case.get("classname") != "test_tier":
            raise ValueError("Unexpected test source")
        if original and case.get("name") == "test_active_pro":
            if (
                len(case) != 1
                or case[0].tag != "failure"
                or len(case[0])
                or "assert 'standard' == 'priority'" not in case[0].get("message", "")
                or 'route("pro", "active")' not in (case[0].text or "")
            ):
                raise ValueError("Expected the specific active Pro assertion")
        elif len(case):
            raise ValueError("Unexpected test outcome")
