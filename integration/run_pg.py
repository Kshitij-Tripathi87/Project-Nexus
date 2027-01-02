"""Run Nexus and upstream Workflo tests on a fresh, private PostgreSQL cluster."""

import asyncio
import os
import secrets
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import asyncpg
from recovery import restore, upgrade

ROOT = Path(__file__).resolve().parents[1]
CP = ROOT / ".engines/workflo/apps/control-plane"


def run():
    joined_local = sys.argv[1:] == ["--joined-local"]
    joined = joined_local or sys.argv[1:] == ["--joined"]
    identity_browser = sys.argv[1:] == ["--identity-browser"]
    review_browser = sys.argv[1:] == ["--review-browser"]
    standalone = identity_browser or review_browser or sys.argv[1:] == ["--nexus"]
    local = ROOT / ".engines" / "pg-bin.txt"
    configured = os.getenv("PG_BIN") or (
        local.read_text().strip() if local.exists() else ""
    )
    if not configured or not Path(configured).is_absolute():
        sys.exit(
            "Set PG_BIN to the absolute directory containing initdb, postgres and pg_ctl."
        )
    tools = Path(configured).resolve(strict=True)
    password = secrets.token_hex(24)
    with tempfile.TemporaryDirectory(
        dir=None if standalone or joined else ROOT / ".engines"
    ) as tmp:
        folder = Path(tmp)
        data = folder / "db"
        pw = folder / "init"
        pw.write_text(password, encoding="ascii")
        subprocess.run(
            [
                tools / "initdb",
                "-D",
                data,
                "-U",
                "postgres",
                "--auth=scram-sha-256",
                "--pwfile",
                pw,
                "--locale=C",
                "--encoding=UTF8",
            ],
            check=True,
        )
        pw.unlink()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        # Keep Unix socket files inside the private fixture directory on Linux CI.
        sockets = [] if os.name == "nt" else ["-c", "unix_socket_directories="]
        pg = subprocess.Popen(
            [
                tools / "postgres",
                "-D",
                data,
                "-h",
                "127.0.0.1",
                "-p",
                str(port),
                *sockets,
            ]
        )
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in {
                "PATH",
                "PATHEXT",
                "SYSTEMROOT",
                "WINDIR",
                "COMSPEC",
                "HOME",
                "USERPROFILE",
                "LOCALAPPDATA",
                "APPDATA",
                "TEMP",
                "TMP",
                "LANG",
                "SYSTEMDRIVE",
            }
        }
        env.update(
            PYTHONPATH=os.pathsep.join(map(str, [ROOT, CP, CP / "tests"])),
            PYTHONUTF8="1",
            REDIS_URL="",
            DATABASE_URL="sqlite+aiosqlite:///:memory:",
        )
        for role, key in [
            ("wf_owner", "WORKFLO_TEST_OWNER_DSN"),
            ("workflo_runtime", "WORKFLO_TEST_POSTGRES_URL"),
        ]:
            env[key] = (
                f"postgresql+asyncpg://{role}:{password}@127.0.0.1:{port}/workflo_test"
            )

        async def prepare():
            for _ in range(120):
                if pg.poll() is not None:
                    raise RuntimeError("Postgres stopped during startup")
                try:
                    conn = await asyncpg.connect(
                        host="127.0.0.1", port=port, user="postgres", password=password
                    )
                    break
                except (OSError, asyncpg.CannotConnectNowError):
                    await asyncio.sleep(0.25)
            else:
                raise TimeoutError("Postgres startup")
            try:
                if sys.argv[1:] == ["--handrail"]:
                    await conn.execute("CREATE DATABASE hr_test")
                    await conn.execute("CREATE DATABASE hr_target")
                    return
                for role in (
                    "wf_owner",
                    "workflo_runtime",
                    "nexus_owner",
                    "nexus_runtime",
                ):
                    await conn.execute(
                        f"CREATE ROLE {role} LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD '{password}'"
                    )
                await conn.execute("CREATE DATABASE workflo_test OWNER wf_owner")
                await conn.execute("CREATE DATABASE nexus_test OWNER nexus_owner")
            finally:
                await conn.close()
            env["NEXUS_TEST_DSN"] = (
                f"postgresql://nexus_runtime:{password}@127.0.0.1:{port}/nexus_test"
            )
            owner = await asyncpg.connect(
                host="127.0.0.1",
                port=port,
                user="nexus_owner",
                database="nexus_test",
                password=password,
            )
            try:
                await upgrade(owner)
            finally:
                await owner.close()
            if standalone:
                return
            for _ in range(2):
                await asyncio.to_thread(
                    subprocess.run,
                    [sys.executable, "-m", "app.db.bootstrap_schema"],
                    cwd=CP,
                    env=dict(env, DATABASE_URL=env["WORKFLO_TEST_OWNER_DSN"]),
                    check=True,
                )
            conn = await asyncpg.connect(
                host="127.0.0.1",
                port=port,
                user="wf_owner",
                database="workflo_test",
                password=password,
            )
            try:
                await conn.execute(
                    "GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA public TO workflo_runtime; REVOKE ALL ON token_cutover,workflo_migrations FROM workflo_runtime"
                )
            finally:
                await conn.close()

        try:
            asyncio.run(prepare())
            if sys.argv[1:] == ["--handrail"]:
                url = f"postgresql://postgres:{password}@127.0.0.1:{port}/"
                env.update(
                    HANDRAIL_PG_CP_ADMIN_URL=url + "hr_test",
                    HANDRAIL_REQUIRE_PG_CONCURRENCY="1",
                    TARGET_DATABASE_URL=url + "hr_target",
                )
                return subprocess.call(
                    [
                        "node",
                        "node_modules/vitest/vitest.mjs",
                        "run",
                        "pg-concurrency/postgres-cp-races.test.ts",
                        "pilot-shadow/postgres-readonly.test.ts",
                    ],
                    cwd=ROOT / ".engines/handrail/tests",
                    env=env,
                )
            if joined:
                command = [sys.executable, "-m", "integration.joined", tmp]
                if joined_local:
                    command.append("--local-observation")
                else:
                    for name in ("CHROME_PATH", "NEXUS_GITHUB_PROXY", "SSL_CERT_FILE", "NEXUS_EXTERNAL_STAGE_EVIDENCE", "NEXUS_KMS_REHEARSAL"):
                        if name in os.environ:
                            env[name] = os.environ[name]
                subprocess.run(command, cwd=ROOT, env=env, check=True)
                asyncio.run(restore(port, password))
                return 0
            if review_browser:
                env["CHROME_PATH"] = os.environ["CHROME_PATH"]
                env["NEXUS_BROWSER"] = "review"
                cases = ["integration/test_control_plane.py", "-s"]
            elif identity_browser:
                if os.getenv("NEXUS_TEST_PUBLIC_GITHUB") == "1":
                    for name in (
                        "NEXUS_TEST_PUBLIC_GITHUB",
                        "NEXUS_GITHUB_PROXY",
                        "SSL_CERT_FILE",
                    ):
                        if name in os.environ:
                            env[name] = os.environ[name]
                if os.getenv("CHROME_PATH"):
                    env["CHROME_PATH"] = os.environ["CHROME_PATH"]
                cases = ["integration/test_identity_browser.py", "-s"]
            elif standalone:
                cases = [
                    "integration/test_control_plane.py",
                    "integration/test_identity.py",
                    "integration/test_assessment.py",
                    "integration/test_demo.py",
                    "integration/test_i4_db.py",
                ]
            elif sys.argv[1:] in (
                ["--browser"],
                ["--pilot"],
                ["--engine-demo"],
                ["--engine-browser"],
            ):
                if (
                    sys.argv[1] in ("--pilot", "--engine-demo")
                    and not sys.stdin.isatty()
                ):
                    sys.exit("Pilot requires an interactive terminal.")
                env["NEXUS_BROWSER"] = (
                    "test"
                    if sys.argv[1] in ("--browser", "--engine-browser")
                    else "pilot"
                )
                if sys.argv[1].startswith("--engine-"):
                    env["NEXUS_ENGINE_DEMO"] = "1"
                if os.getenv("CHROME_PATH"):
                    env["CHROME_PATH"] = os.environ["CHROME_PATH"]
                cases = [str(ROOT / "integration/test_engines.py"), "-s"]
            else:
                cases = sys.argv[1:] or [
                    "tests/test_agent_missions.py",
                    str(ROOT / "integration/test_engines.py"),
                ]
            result = subprocess.call(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q",
                    "--tb=short",
                    "--asyncio-mode=auto",
                    *cases,
                ],
                cwd=ROOT if standalone else CP,
                env=env,
            )
            if result == 0:
                asyncio.run(restore(port, password))
            return result
        finally:
            if pg.poll() is None:
                subprocess.run(
                    [tools / "pg_ctl", "-D", data, "-m", "fast", "-w", "stop"],
                    check=True,
                )
                pg.wait(timeout=20)


if __name__ == "__main__":
    sys.exit(run())
