"""Independent QA intake. A Workflo development claim alone never establishes pass."""

from dataclasses import dataclass
from uuid import UUID

from pydantic import ValidationError
from workflo_schema.contracts.canonical import sha256_digest
from workflo_schema.contracts.dispatch import Completion
from workflo_schema.sandbox import RunReport


@dataclass(frozen=True)
class Attempt:
    run: UUID
    attempt: UUID
    lease: UUID
    generation: int
    source_digest: str
    image_digest: str
    started_ms: int
    deadline_ms: int
    sandbox_id: str | None = None


@dataclass(frozen=True)
class HostRecord:
    """Supplied by an independent, trusted host store only. Never deserialize from a guest."""

    scope: Attempt
    report_digest: str
    receipt_digest: str
    recorded_ms: int
    exit_code: int
    uploaded: bool
    teardown_confirmed: bool


def assess(
    scope: Attempt,
    claim: Completion,
    report: bytes | None,
    host: HostRecord | None,
    now_ms: int,
) -> str:
    if not report or len(report) > 1048576 or not host:
        return "inconclusive"
    if (
        host.scope != scope
        or not host.uploaded
        or not host.teardown_confirmed
        or not scope.started_ms <= host.recorded_ms <= now_ms <= scope.deadline_ms
        or claim.lease_id != scope.lease
        or claim.generation != scope.generation
        or claim.source_digest != scope.source_digest
        or claim.image_digest != scope.image_digest
        or claim.receipt_digest != host.receipt_digest
        or not sha256_digest(report) == host.report_digest == claim.report_digest
    ):
        return "inconclusive"
    try:
        parsed = RunReport.model_validate_json(report, strict=True)
        Completion.model_validate(claim.model_dump())
    except ValidationError:
        return "inconclusive"
    if (
        parsed.run_id != str(scope.run)
        or not parsed.sandbox_id.strip()
        or parsed.sandbox_id != scope.sandbox_id
        or parsed.collection_error
        or parsed.pytest_timed_out
        or claim.pytest_timed_out
        or parsed.pytest_exit_code != host.exit_code
        or host.exit_code != claim.pytest_exit_code
        or any(
            getattr(parsed, key) != getattr(claim, key)
            for key in (
                "passed",
                "failed",
                "skipped",
                "total",
                "test_results",
                "test_results_truncated",
            )
        )
    ):
        return "inconclusive"
    if host.exit_code == 1 and parsed.failed > 0:
        return "fail"
    if claim.qa == "pass" and host.exit_code == 0 and not parsed.test_results_truncated:
        return "pass"
    return "inconclusive"
