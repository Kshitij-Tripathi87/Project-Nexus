#!/usr/bin/env bash
# Developer-owned environment, no cloud connections, no model or target execution.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
NEXUS_ROOT="$PWD"
: "${WORKFLO_ROOT:?Set WORKFLO_ROOT to the absolute pinned Workflo checkout}"
test "$(git -C "$WORKFLO_ROOT" rev-parse HEAD^{tree})" = adae8842fbd8762c0f0a045466acfdf49756c22f
python -c 'import os,sys; assert os.geteuid() != 0 and sys.prefix != sys.base_prefix, "non-root virtualenv required"'
export PYTHONPATH="$WORKFLO_ROOT/worker/src:$WORKFLO_ROOT/packages/workflo-schema/src:$NEXUS_ROOT"
export PYTHONDONTWRITEBYTECODE=1
python -m pip check
python -m pytest -q -o asyncio_default_fixture_loop_scope=function integration/p30/test_context_evidence.py integration/p30/test_qa_authority.py integration/p29/test_evidence.py integration/p29/test_independent.py integration/p19/test_qa_rehearsal.py integration/test_isolation.py integration/test_dispatch.py integration/test_p1.py integration/test_observe.py integration/test_audit.py integration/test_record_journal.py integration/test_assessment.py
python -m nexus.contracts --check
(cd synthetic/support_tier && python -m pytest -q tests)
(cd "$WORKFLO_ROOT" && python -m pytest -q worker/tests/test_p{21,23,24,25,26,27,28,29,30}.py)
npm test
npm run build
# Optional local PostgreSQL and HTTPS browser tests. Never use a customer endpoint.
if [[ "${NEXUS_TEST_LOCAL_DB:-0}" == 1 ]]; then
  : "${PG_BIN:?Set PG_BIN to a local PostgreSQL 16 bin directory}"
  : "${CHROME_PATH:?Set CHROME_PATH to an installed Chromium executable}"
  python -I -c 'import workflo_schema' || { echo "Install the pinned Workflo schema in the active venv before database qualification." >&2; exit 1; }
  mkdir -p .engines
  python integration/run_pg.py --nexus
  python integration/run_pg.py --identity-browser
fi
