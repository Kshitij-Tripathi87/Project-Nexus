"""Private PostgreSQL cluster and loopback-only authenticated fixture console."""

import asyncio
import json
import os
import secrets
import socket
import subprocess
import sys
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import asyncpg
import uvicorn
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from integration.recovery import migrate
from nexus.api import Config, Grant, build_api, now
from nexus.canonical import digest, encode
from nexus.control import Scope
from nexus.demo import verify
from nexus.runtime import mount_console

ROOT = Path(__file__).resolve().parents[1]


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def serve(folder, pgport, testing, repeat=False):
    password = (folder / "password").read_text()
    runtime_password = secrets.token_hex(32)
    signer = Ed25519PrivateKey.from_private_bytes((folder / "key").read_bytes())
    connection = {
        "host": "127.0.0.1",
        "port": pgport,
        "password": password,
        "database": "postgres",
        "command_timeout": 15,
    }
    owner = await asyncpg.connect(**connection, user="postgres")
    try:
        if not await owner.fetchval(
            "SELECT 1 FROM pg_roles WHERE rolname='nexus_runtime'"
        ):
            await owner.execute("CREATE ROLE nexus_runtime LOGIN NOBYPASSRLS")
        await owner.execute(
            "ALTER ROLE nexus_runtime PASSWORD '" + runtime_password + "'"
        )
        await migrate(owner)
        if not await owner.fetchval("SELECT 1 FROM nexus.bindings"):
            await owner.execute(
                "INSERT INTO nexus.bindings VALUES($1,$2,$3,$4,$5,$6,$7,NULL)",
                *(uuid4() for _ in range(5)),
                encode({"fixture": True}),
                digest({"fixture": True}),
            )
        row = await owner.fetchrow(
            "SELECT * FROM nexus.bindings WHERE digest=$1", digest({"fixture": True})
        )
    finally:
        await owner.close()
    scope = Scope(
        **{k: row[k] for k in ("tenant", "workspace", "project", "environment")}
    )
    token = secrets.token_urlsafe(32)
    expiry = now() + timedelta(hours=2)
    grant = Grant(
        actor=uuid4(),
        role="reviewer",
        audience="nexus.v1",
        expires=expiry,
        step_up_until=expiry,
    )
    cfg = Config(
        scope=scope,
        binding_id=row["id"],
        worker_id=row["id"],
        signing_id="fixture-only",
        grants={sha256(token.encode()).hexdigest(): grant},
    )
    connection["password"] = runtime_password
    evidence = folder / "evidence"
    evidence.mkdir(exist_ok=True)
    (evidence / "public.bin").write_bytes(signer.public_key().public_bytes_raw())
    async with asyncpg.create_pool(
        **connection, user="nexus_runtime", min_size=1, max_size=5
    ) as pool:
        api = build_api(pool, cfg, (), signer, {}, synthetic=True, demo=True)
        mount_console(api)
        address = port() if testing else 8091
        url = f"http://127.0.0.1:{address}/console/"
        server = uvicorn.Server(
            uvicorn.Config(
                api,
                host="127.0.0.1",
                port=address,
                access_log=False,
                proxy_headers=False,
            )
        )
        if not testing:
            print(url, "Local reviewer token (2 hours)", token, flush=True)
            await server.serve()
            return
        running = asyncio.create_task(server.serve())
        try:
            while not server.started:
                if running.done():
                    raise RuntimeError("Server failed")
                await asyncio.sleep(0.05)
            await asyncio.to_thread(
                subprocess.run,
                ["node", "integration/demo.mjs"],
                input=json.dumps(
                    {
                        "url": url,
                        "token": token,
                        "folder": str(evidence),
                        "repeat": repeat,
                    }
                ),
                text=True,
                check=True,
                timeout=100,
            )
            for path in evidence.glob("*.json"):
                body = verify(json.loads(path.read_bytes()), signer.public_key())
                verify(body["report"], signer.public_key())
        finally:
            server.should_exit = True
            await running


def main():
    args = sys.argv[1:]
    testing = args == ["test"]
    folder = ROOT / (
        ".nexus-demo-test-" + uuid4().hex[:8] if testing else ".nexus-demo"
    )
    if args and args[0] == "verify":
        body = verify(
            json.loads(Path(args[1]).read_bytes()),
            Ed25519PublicKey.from_public_bytes(
                (
                    Path(args[2])
                    if len(args) == 3
                    else folder / "evidence" / "public.bin"
                ).read_bytes()
            ),
        )
        print("Valid local signature", body["mission"], body["state"])
        return
    data = folder / "db"
    if args == ["reset"]:
        if folder.exists():
            if (
                folder.is_symlink()
                or (data / "postmaster.pid").exists()
                or not (folder / "key").is_file()
            ):
                sys.exit("Stop the demo first or inspect unexpected data directory.")
            folder.rename(ROOT / (".nexus-demo-backup-" + uuid4().hex))
        return
    tools = Path(
        os.getenv("PG_BIN") or (ROOT / ".engines/pg-bin.txt").read_text().strip()
    ).resolve(strict=True)
    if not folder.exists():
        folder.mkdir(mode=0o700)
        (folder / "password").write_text(secrets.token_hex(32))
        (folder / "key").write_bytes(Ed25519PrivateKey.generate().private_bytes_raw())
        subprocess.run(
            [
                tools / "initdb",
                "-D",
                data,
                "-U",
                "postgres",
                "--auth=scram-sha-256",
                "--pwfile",
                folder / "password",
                "--locale=C",
                "--encoding=UTF8",
            ],
            check=True,
        )
    print("Local demo directory", folder, flush=True)
    for repeat in [False, True] if testing else [False]:
        pgport = port()
        ctl = [tools / "pg_ctl", "-D", data, "-w"]
        options = f"-h 127.0.0.1 -p {pgport}" + (" -k ''" if os.name != "nt" else "")
        subprocess.run(
            [*ctl, "-l", folder / "postgres.log", "-o", options, "start"], check=True
        )
        try:
            asyncio.run(serve(folder, pgport, testing, repeat))
        finally:
            subprocess.run([*ctl, "-m", "fast", "stop"], check=True)


if __name__ == "__main__":
    main()
