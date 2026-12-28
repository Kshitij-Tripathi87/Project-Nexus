#!/usr/bin/env bash
# Invoke on the disposable host using its approved lab identity.
set -euo pipefail
umask 077
[[ $# == 4 ]] || { echo 'Usage: bash run_gate_b.sh WORKFLO APPROVED_SHA256SUMS NEW_OUTPUT preflight|run'; exit 2; }
repo=$(realpath "$1")
pins=$(realpath "$2")
out=$(realpath -m "$3")
mode=$4
[[ $mode == preflight || $mode == run ]]
mkdir -- "$out"
status=BLOCKED
finish() {
  printf 'hardware=%s\ngate_b=BLOCKED\nautonomous_execution=disabled\n' "$status" > "$out/assessment.txt"
  (cd "$out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
}
trap finish EXIT
exec > "$out/runner.log" 2>&1
[[ $(uname -s) == Linux ]]
uname -srm
cd "$repo"
pin=9782c2bd62de38c40d6e1b94506ea85b807cd2df
[[ $(git rev-parse HEAD) == "$pin" && -z $(git status --porcelain) ]]
printf '%s\n' "$pin" > "$out/workflo-head.txt"
: "${WORKFLO_SLICE_KERNEL:?approved absolute kernel path required}" "${WORKFLO_SLICE_ROOTFS:?approved absolute rootfs path required}"
[[ -c /dev/kvm && -r /dev/kvm && -w /dev/kvm && $(id -u) == 0 ]] || { echo 'Fixture requires approved root identity with KVM access'; exit 2; }
command -v nft
# Compare the four files the fixture will actually use against independent release pins.
python - "$pins" "$(command -v firecracker)" "$(command -v jailer)" "$WORKFLO_SLICE_KERNEL" "$WORKFLO_SLICE_ROOTFS" <<'PY'
import hashlib, pathlib, sys
pins = pathlib.Path(sys.argv[1]).read_text().splitlines()
paths = list(map(pathlib.Path, sys.argv[2:]))
if len(pins) != 4 or len(set(paths)) != 4:
    sys.exit("Four distinct pinned artifacts required")
for path in paths:
    if not path.is_absolute() or not path.is_file():
        sys.exit("Missing absolute artifact path")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if f"{digest}  {path}" not in pins:
        sys.exit(f"Pin mismatch for {path.name}")
PY
cp "$pins" "$out/artifact-pins.txt"
firecracker --version
jailer --version
export PYTHONPATH="$repo/worker/src:$repo/packages/workflo-schema/src"
export PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
[[ $mode == run ]] || { status=NOT_RUN; exit 0; }
[[ ${WORKFLO_SLICE_ROOTFS_READY:-} == 1 ]]
status=FAIL
timeout 600 python -m pytest -p no:cacheprovider -q -rs --tb=short --basetemp="$out/tmp" --junitxml="$out/junit.xml" worker/tests/integration/test_kvm_boot.py > "$out/pytest.log" 2>&1
python - "$out" <<'PY'
import json, pathlib, shutil, sys, xml.etree.ElementTree as ET
from workflo_schema.contracts.receipt import TeardownVerificationV1
out = pathlib.Path(sys.argv[1])
cases = ET.parse(out/"junit.xml").findall(".//testcase")
required = {"test_probe_reports_kvm_honestly", "test_probe_reports_pinned_toolchain_when_present", "test_slice_end_to_end_on_kvm"}
if len(cases)!=3 or {c.get("name") for c in cases}!=required or any(c.find(k) is not None for c in cases for k in ("error","skipped","failure")):
    sys.exit("Hardware test missing, skipped or failed")
reports = list((out/"tmp").glob("*/reports/slice-report-*.json"))
if len(reports)!=1:
    sys.exit("Expected one retained slice report")
r=json.loads(reports[0].read_bytes())
cleanup=TeardownVerificationV1.model_validate(r["teardown"])
if (r["error"] or r["execution_status"]!="completed" or r["qa_status"]!="pass" or
    r["trust_status"]!="verified_clean" or not cleanup.all_passed() or r["termination"] not in ("forced","graceful")):
    sys.exit("Incomplete lifecycle or cleanup")
shutil.copyfile(reports[0],out/"lifecycle.json")
PY
status=PASS_PENDING_REVIEW
