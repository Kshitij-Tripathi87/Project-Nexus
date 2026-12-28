"""NX-103 parser-to-contract checks, without running guest code."""

from uuid import uuid4

import pytest
from pydantic import ValidationError
from workflo_schema.contracts.dispatch import Completion
from workflo_worker.executor import _parse_results


@pytest.mark.parametrize(
    "report",
    [
        None,
        "",
        "not JSON",
        '{"summary":',
        '{"summary":{"total":0}}',
        '{"summary":{"total":1,"passed":1},"tests":[]}',
    ],
)
def test_incomplete_report_cannot_support_pass(report, tmp_path):
    path = tmp_path / "result.json"
    if report is not None:
        path.write_text(report)
    parsed = _parse_results(path)
    assert not parsed.test_results
    with pytest.raises(ValidationError, match="QA pass"):
        Completion(
            schema_version="2",
            lease_id=uuid4(),
            generation=1,
            sequence=1,
            qa="pass",
            pytest_exit_code=0,
            duration_ms=1,
            total=parsed.total,
            passed=parsed.passed,
            failed=parsed.failed,
            skipped=parsed.skipped,
            test_results=parsed.test_results,
            **{
                name + "_digest": "sha256:" + "1" * 64
                for name in ("source", "image", "report", "receipt")
            },
        )


def test_host_evidence_required_for_qa():
    from dataclasses import replace

    from workflo_schema.contracts.canonical import sha256_digest
    from workflo_schema.sandbox import RunReport

    from nexus.qa import Attempt, HostRecord, assess

    scope = Attempt(
        uuid4(),
        uuid4(),
        uuid4(),
        1,
        "sha256:" + "a" * 64,
        "sha256:" + "b" * 64,
        100,
        200,
        sandbox_id="fixture",
    )
    parsed = RunReport(
        sandbox_id="fixture",
        run_id=str(scope.run),
        total=1,
        passed=1,
        pytest_exit_code=0,
        test_results=[
            {
                "nodeid": "tests/test_qa.py::test_ok",
                "status": "passed",
                "duration_ms": 5,
            }
        ],
    )
    report = parsed.model_dump_json().encode()
    host = HostRecord(
        scope, sha256_digest(report), "sha256:" + "c" * 64, 140, 0, True, True
    )
    claim = Completion(
        schema_version="2",
        lease_id=scope.lease,
        generation=1,
        sequence=4,
        qa="pass",
        pytest_exit_code=0,
        total=1,
        passed=1,
        failed=0,
        skipped=0,
        duration_ms=5,
        test_results=parsed.test_results,
        source_digest=scope.source_digest,
        image_digest=scope.image_digest,
        report_digest=host.report_digest,
        receipt_digest=host.receipt_digest,
    )
    assert assess(scope, claim, report, host, 150) == "pass"
    # Even an internally consistent upload cannot substitute an unidentified run.
    for change in (
        {"run_id": None},
        {"run_id": ""},
        {"sandbox_id": ""},
        {"sandbox_id": "other"},
    ):
        altered = parsed.model_copy(update=change).model_dump_json().encode()
        fingerprint = sha256_digest(altered)
        assert (
            assess(
                scope,
                claim.model_copy(update={"report_digest": fingerprint}),
                altered,
                replace(host, report_digest=fingerprint),
                150,
            )
            == "inconclusive"
        )
    for record in (
        None,
        replace(host, scope=replace(scope, attempt=uuid4())),
        replace(host, uploaded=False),
        replace(host, exit_code=1),
        replace(host, recorded_ms=90),
        replace(host, teardown_confirmed=False),
        replace(host, receipt_digest=""),
    ):
        assert assess(scope, claim, report, record, 150) == "inconclusive"
    assert assess(scope, claim, report, host, 201) == "inconclusive"
    for raw in (None, report[:-1], b"{}", b"invalid"):
        assert assess(scope, claim, raw, host, 150) == "inconclusive"
