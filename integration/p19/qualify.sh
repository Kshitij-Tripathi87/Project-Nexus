#!/usr/bin/env bash
# Run from the Nexus root after building the console. Credentials stay local.
set -euo pipefail
umask 077
: "${WORKFLO_ROOT:?absolute path to Workflo checkout}" "${PG_BIN:?absolute PostgreSQL bin path}"
[[ "$WORKFLO_ROOT" == /* && "$PG_BIN" == /* && "$EUID" != 0 ]]
export PYTHONPATH="$WORKFLO_ROOT/worker/src:$WORKFLO_ROOT/packages/workflo-schema/src:$PWD"
export PYTHONDONTWRITEBYTECODE=1 P19_DISPOSABLE=1
sandbox=$(mktemp -d)
export PGDATA="$sandbox/db"
port=$(python -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
python -c 'import secrets;print(secrets.token_hex(24))' >"$sandbox/password"
export P19_DSN="postgresql://postgres:$(cat "$sandbox/password")@127.0.0.1:$port/postgres"
cleanup(){
  if [[ -f "$PGDATA/postmaster.pid" ]]; then
    "$PG_BIN/pg_ctl" -m fast stop || return 1
  fi
  rm -rf -- "$sandbox"
}
trap cleanup EXIT
"$PG_BIN/initdb" -D "$PGDATA" -U postgres --pwfile="$sandbox/password" -A scram-sha-256 --no-locale -E UTF8 >"$sandbox/init.log"
"$PG_BIN/pg_ctl" -o "-k '' -p $port -h 127.0.0.1" -l "$sandbox/postgres.log" start
python "$WORKFLO_ROOT/worker/qualify_scheduler.py"
"$PG_BIN/pg_ctl" -m fast restart -l "$sandbox/postgres.log"
python - <<'PY'
import os,asyncpg,asyncio
async def check():
    db=await asyncpg.connect(os.environ["P19_DSN"])
    row=await db.fetchrow("""SELECT count(*) FILTER(WHERE claimed_at IS NOT NULL) AS spent,
        count(*) FILTER(WHERE claimed_at IS NULL AND revoked_at IS NOT NULL) AS revoked
        FROM wf_shadow.jobs JOIN wf_shadow.keys USING(tenant,kid)""")
    assert tuple(row)==(1,1)
    print("PostgreSQL restart retained one spend and one outstanding revoked grant")
    await db.close()
asyncio.run(check())
PY
python -m integration.p19.journey
