"""P12. Disposable native staging only. Run via integration/run_pg.py --joined."""

import asyncio
import hashlib
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import asyncpg
import httpx
import uvicorn
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nexus.api import Config, Grant, build_api, now
from nexus.audit import verify_records
from nexus.canonical import digest, encode, sign
from nexus.control import Coordinator, Scope
from nexus.delivery import GitHubSource, context
from nexus.engines import ShadowPolicy
from nexus.federation import ReviewSource
from nexus.observe import Binding
from nexus.runtime import mount_console, worker

ROOT = Path.cwd()
ENGINES = ROOT / ".engines"
OUT = ENGINES
SHA = "9782c2bd62de38c40d6e1b94506ea85b807cd2df"
REPO = "Kshitij-Tripathi87/workflo"
RUN = 52728410413
LOCAL_OBSERVATION = False


def node_environment():
    return {
        key: os.environ[key]
        for key in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "WINDIR", "COMSPEC")
        if key in os.environ
    }


def public(key):
    return key.public_key().public_bytes_raw().hex()


@asynccontextmanager
async def listen(app):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(
            uvicorn.Config(
                app,
                access_log=False,
                log_level="warning",
                proxy_headers=False,
                lifespan="off",
            )
        )
        task = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            async with asyncio.timeout(10):
                while not server.started:
                    if task.done():
                        await task
                        raise RuntimeError("Startup failed")
                    await asyncio.sleep(0.05)
            async with httpx.AsyncClient(
                base_url=f"http://127.0.0.1:{sock.getsockname()[1]}",
                trust_env=False,
                timeout=40,
            ) as client:
                yield client
        finally:
            server.should_exit = True
            await task


def checked_handrail():
    tests = ENGINES / "handrail-p12/tests"
    version = subprocess.check_output(
        ["git", "-C", str(tests), "rev-parse", "HEAD"], text=True
    ).strip()
    if (
        version != "ca81267af969ab20611574dafdcded217d86acc0d9ac0b94820610f408862834"
        or subprocess.check_output(
            ["git", "-C", str(tests), "status", "--porcelain", "--untracked-files=no"]
        )
    ):
        raise RuntimeError("Expected clean Handrail P12 pin")
    if not (tests / "node_modules/@handrail/control-plane-api/dist/index.js").is_file():
        raise RuntimeError("Build the pinned Handrail workspace before the native rehearsal")
    return tests


@asynccontextmanager
async def handrail(tmp, tests=None):
    if tests is None:
        tests = await asyncio.to_thread(checked_handrail)
    script = tmp / "joined.mts"
    script.write_bytes((ROOT / "integration/joined.mts").read_bytes())
    modules = tmp / "node_modules"
    if os.name == "nt":
        await asyncio.to_thread(
            subprocess.run,
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                "New-Item -ItemType Junction -Path $env:JOINED_LINK -Target $env:JOINED_MODULES | Out-Null",
            ],
            env={
                **os.environ,
                "JOINED_LINK": str(modules),
                "JOINED_MODULES": str(tests / "node_modules"),
            },
            check=True,
        )
    else:
        modules.symlink_to(tests / "node_modules", target_is_directory=True)
    child = await asyncio.create_subprocess_exec(
        "node",
        "--import",
        (tests / "node_modules/tsx/dist/loader.mjs").as_uri(),
        str(script),
        str(tests.parent),
        stdin=-1,
        stdout=-1,
        env={**node_environment(), "HOME": str(tmp), "LOCALAPPDATA": str(tmp)},
    )
    try:
        raw = await asyncio.wait_for(child.stdout.readline(), 30)
        if not raw:
            raise RuntimeError("Native Handrail exited without a startup record")
        info = json.loads(raw)
        async with httpx.AsyncClient(
            base_url=f"http://127.0.0.1:{info.pop('port')}", trust_env=False
        ) as hr:
            yield hr, info
    finally:
        child.stdin.close()
        try:
            await asyncio.wait_for(child.wait(), 15)
        except TimeoutError:
            child.kill()
            await child.wait()
            raise
    assert child.returncode == 0


def bundle():
    # Package the pinned Python service, never the patched development worktree.
    repo = ENGINES / "workflo"
    tree = SHA + ":apps/control-plane/app"

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    files = git("ls-tree", "-r", "--name-only", tree).decode().splitlines()
    target = TMP / "service/app"
    manifest = {}
    for name in files:
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        data = git("show", tree + "/" + name)
        path.write_bytes(data)
        manifest[name] = hashlib.sha256(data).hexdigest()
    return target, digest(manifest)


async def native(wf, image):
    async def account():
        data = {"email": f"{uuid4()}@example.invalid", "password": str(uuid4())}
        user = (await wf.post("/v1/auth/signup", data=data)).raise_for_status().json()
        session = (await wf.post("/v1/auth/login", data=data)).raise_for_status().json()
        return user, {"Authorization": "Bearer " + session["access_token"]}

    owner, admin = await account()
    dev, headers = await account()
    org, pid = owner["org_id"], owner["project_id"]
    root = "/v1/workspaces/" + org
    invitation = (
        (
            await wf.post(
                root + "/invitations",
                headers=admin,
                json={"role": "developer", "user_id": dev["user_id"]},
            )
        )
        .raise_for_status()
        .json()
    )
    (
        await wf.post(
            "/v1/workspaces/invitations/" + invitation["id"] + "/accept",
            headers=headers,
        )
    ).raise_for_status()
    (
        await wf.put(
            root + "/projects/" + pid + "/members/" + dev["user_id"], headers=admin
        )
    ).raise_for_status()
    common = {
        "schema_version": "2",
        "repository": REPO,
        "profile": "python-pytest@1.0.0",
        "pool": str(uuid4()),
    }
    policy = (
        (
            await wf.put(
                "/v2/projects/" + pid + "/policy",
                params={"org": org},
                headers=admin,
                json=dict(common, image=image, queue_limit=5, timeout_seconds=300),
            )
        )
        .raise_for_status()
        .json()
    )

    async def post(path, params, body):
        return (
            (
                await wf.post(
                    path,
                    params=params,
                    headers={**headers, "Idempotency-Key": str(uuid4())},
                    json=body,
                )
            )
            .raise_for_status()
            .json()
        )

    run = await post(
        "/v2/runs",
        {"org": org},
        dict(common, project_id=pid, commit=SHA, policy_digest=policy["digest"]),
    )
    assert run["state"] == "ADMITTED"
    rid = run["run_id"]
    m = await post("/v2/runs/" + rid + "/missions", {"org": org, "project": pid}, {})
    assert m["status"] == "completed" and m["source_commit"] == SHA
    from integration.revision_regression import check

    previous = "25f02dd2b12672bebc206aa4f57660573f9049da"
    alt = await post(
        "/v2/runs",
        {"org": org},
        dict(common, project_id=pid, commit=previous, policy_digest=policy["digest"]),
    )
    second = await post(
        "/v2/runs/" + alt["run_id"] + "/missions", {"org": org, "project": pid}, {}
    )
    case = await check(wf, headers, org, pid, m, second, SHA, previous)
    print("Workflo admitted and inspected pinned revision", flush=True)
    return (
        case,
        {"org": org, "project": pid, "run": rid, "mission": m["id"]},
        headers["Authorization"].split()[1],
    )


def stage_regression(target):
    # Run the pinned Workflo tests against the packaged app in a separate process.
    import xml.etree.ElementTree as ET

    relative = "apps/control-plane/tests/test_agent_missions.py"
    suite = subprocess.check_output(
        ["git", "-C", str(ENGINES / "workflo"), "show", SHA + ":" + relative]
    )
    test = target.parent / "test_agent_missions.py"
    test.write_bytes(suite)
    reports = []
    # Each process gets its own in-memory authentication rate limiter.
    for case in (
        "mission_inspects_admitted_run_without_changing_it",
        "mission_idempotent_replay_and_conflict",
        "mission_reads_and_cross_workspace_denial",
        "activity_append_only_invisible_cross_project_and_durable",
        "twelve_accounts_two_tenants_mission_permissions",
    ):
        report = TMP / (case + ".xml")
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "pytest",
                "-q",
                "--asyncio-mode=auto",
                str(test) + "::test_" + case,
                "--junitxml",
                str(report),
            ],
            cwd=target.parent,
            timeout=60,
            check=True,
        )
        cases = ET.parse(report).findall(".//testcase")
        assert len(cases) == 1 and len(cases[0]) == 0
        xml = ET.parse(report)
        for suite_node in xml.iter("testsuite"):
            suite_node.attrib.pop("hostname", None)
        reports.append(ET.tostring(xml.getroot(), encoding="unicode"))
    return reports, suite


def summarize(reports, suite, case):
    reports.append(case)
    suite += (ROOT / "integration/revision_regression.py").read_bytes()
    raw = encode(reports).encode()
    (OUT / "p14-workflo.json").write_bytes(raw)
    return {
        "passed": len(reports),
        "report": "sha256:" + hashlib.sha256(raw).hexdigest(),
        "suite": "sha256:" + hashlib.sha256(suite).hexdigest(),
    }


async def main(routing):
    tests = await asyncio.to_thread(checked_handrail)
    target, image = bundle()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(target.parent))
    os.environ.update(
        DATABASE_URL=os.environ["WORKFLO_TEST_POSTGRES_URL"],
        RLS_ENABLED="true",
        MASTER_KEK_HEX=secrets.token_hex(32),
        TOKEN_LOOKUP_KEYS="1:" + secrets.token_hex(32),
        JWT_SECRET=secrets.token_hex(48),
        AGENT_EVIDENCE_DIR=str(TMP / "proof"),
    )
    built_at = int(time.time())
    reports, suite = stage_regression(target)
    from app.db.database import verify_production_database
    from app.main import app

    assert (await verify_production_database())["runtime_role"] == "workflo_runtime"
    assert Path(sys.modules["app.main"].__file__).resolve() == target / "main.py"
    async with listen(app) as wf:
        case, ids, token = await native(wf, image)
        regression = summarize(reports, suite, case)
        regression["routing"] = routing
        async with (
            handrail(TMP, tests) as (hr, info),
            asyncpg.create_pool(
                os.environ["NEXUS_TEST_DSN"], min_size=1, max_size=5
            ) as pool,
        ):
            refs = Binding(
                **ids,
                tenant=info["tenant"],
                environment=info["environment"],
                proposal=info["sources"][0]["proposal"],
            )
            monitor = await asyncio.create_subprocess_exec(
                sys.executable,
                "-I",
                str(ROOT / "integration/runtime_observer.py"),
                str(target),
                str(wf.base_url.port),
                env=node_environment(),
                stdin=-1,
                stdout=-1,
            )
            try:
                observed = await journey(
                    pool,
                    refs,
                    (wf, hr, token, info["token"]),
                    info["sources"],
                    monitor,
                    image,
                    regression,
                    built_at,
                )
            finally:
                if monitor.returncode is None:
                    monitor.kill()
                await monitor.wait()
        if LOCAL_OBSERVATION:
            readback = (TMP / "shadow-readback.json").read_bytes()
            (OUT / "handrail-readback.json").write_bytes(readback)
            signer, observations = observed
            observations["handrail_readback"] = json.loads(readback)
            signed_observations = sign(observations, signer)
            (OUT / "local-observations.json").write_bytes(encode(signed_observations).encode())


async def journey(pool, refs, engines, sources, monitor, image, regression, built_at):
    scope = Scope(*(uuid4() for _ in range(4)))
    signer, builder = (Ed25519PrivateKey.generate() for _ in range(2))
    tokens = {
        role: secrets.token_urlsafe(32) for role in ("reader", "engineer", "reviewer")
    }
    grants = {
        hashlib.sha256(t.encode()).hexdigest(): Grant(
            actor=uuid4(),
            role=r,
            audience="nexus.v1",
            expires=now() + timedelta(minutes=30),
            step_up_until=now() + timedelta(minutes=5),
        )
        for r, t in tokens.items()
    }
    policy = ShadowPolicy(
        source_commit=SHA,
        environment="staging",
        customer_id="cus_101",
        support_tier="priority",
    )
    c = Coordinator(pool, scope, uuid4(), engines, policy=policy)
    bid = await c.register(refs)
    qa_signer = Ed25519PrivateKey.generate()
    github = GitHubSource(
        qa_key=public(qa_signer),
        qa_suite=regression["suite"],
        repository=REPO,
        repository_id=1349159182,
        workflow_id=344296312,
        builder=public(builder),
        observer=(await asyncio.wait_for(monitor.stdout.readline(), 10))
        .decode()
        .strip(),
    )

    class Staging(Config):
        review_sources: tuple[ReviewSource, ...]

    assert (
        len(sources)
        == len({s["proposal"] for s in sources})
        == len({s["customer"] for s in sources})
        == 5
    )
    cfg = Staging(
        scope=scope,
        worker_id=c.actor,
        grants=grants,
        binding_id=bid,
        signing_id="p14-disposable",
        dispatch_public_hex=public(signer),
        policy=policy,
        github=github,
        review_sources=sources,
    )
    rehearsal = None
    if os.getenv("NEXUS_P21_HOME"):
        from integration.p21.session import Session
        rehearsal = Session(
            Path(os.environ["NEXUS_P21_HOME"]), Path(os.environ["WORKFLO_ROOT"])
        )
    elif os.getenv("NEXUS_P20_HOME"):
        from integration.p20.run import Session

        rehearsal = Session(
            Path(os.environ["NEXUS_P20_HOME"]), Path(os.environ["WORKFLO_ROOT"])
        )
    elif os.getenv("NEXUS_P19_WORKFLO"):
        from integration.p19.propose import Rehearsal

        rehearsal = Rehearsal(Path(os.environ["NEXUS_P19_WORKFLO"]))
    app = build_api(pool, cfg, engines, signer, {}, synthetic=True, proposal_store=rehearsal)
    mount_console(app)
    async with listen(app) as api:
        base = "/nexus/v1/missions"

        async def request(path, body=None, role="engineer", version=1, expected=None):
            h = {
                "Authorization": "Bearer " + tokens[role],
                "Idempotency-Key": str(uuid4()),
                "If-Match": f'"{version}"',
            }
            r = await api.request(
                "GET" if body is None else "POST", path, json=body, headers=h
            )
            if expected:
                assert r.status_code == expected, (path, r.status_code)
                return
            assert r.is_success, (path, r.status_code, r.text[:180])
            return r.json()["data"]

        assert (await api.get(base)).status_code == 401
        create = {
            "workspace_id": str(scope.workspace),
            "project_id": str(scope.project),
            "environment_id": str(scope.environment),
            "intent": "Check priority routing for paid accounts",
            "workflow_profile": "shadow.v1",
        }
        await request(base, create, "reader", expected=403)
        m = await request(base, create)
        mid = m["mission_id"]
        root = base + "/" + mid
        if rehearsal is not None:
            from uuid import UUID

            await rehearsal.attach(cfg, await c.detail(UUID(mid)))
            assert (await request(root))["proposal_proof"]["state"] == "rehearsed"
        accept = {
            "plan_version": 1,
            "plan_digest": m["plan_digest"],
            "acceptance_reason": "Inspect staging only",
        }
        await request(root + "/plan/accept", accept, "reviewer")
        await worker(pool, cfg, engines, lambda: cfg).run_once()
        a = await request(root + "/assessment")
        print("Mission", a["state"], a["preview"], a["inspected_sha"], flush=True)
        assert (
            a["state"] == "observed"
            and a["inspected_sha"] == SHA
            and a["preview"] == "current"
        )
        assert a["workflo_id"] != str(refs.mission) and a["inspected_run"] == str(
            refs.run
        )
        proof = (TMP / "proof/missions" / (a["workflo_id"] + ".json")).read_bytes()
        assert "sha256:" + hashlib.sha256(proof).hexdigest() == a["inspection_digest"]
        if LOCAL_OBSERVATION:
            from nexus.audit import verify_assessment
            from nexus.records import inspect

            previews = await asyncio.gather(*(inspect(engines, refs, x) for x in cfg.review_sources))
            assert all(previews) and a["handrail_id"] not in {p["id"] for p in previews}
            packet = await request(root + "/assessment/export", role="reviewer")
            assessment = verify_assessment(packet, signer.public_key(), a["identity"])
            assert assessment["qa"] == assessment["provider_verification"] == "unproven"
            assert assessment["execution_allowed"] is False and assessment["record_set"] is None
            (OUT / "assessment.json").write_bytes(encode(packet).encode())
            (OUT / "nexus-public.hex").write_text(public(signer))
            (OUT / "workflo-inspection.json").write_bytes(proof)
            return signer, {
                "schema": "nexus.local-shadow-observation.v1",
                "mode": "disposable_shadow",
                "mission": str(mid),
                "assessment_digest": digest(packet),
                "workflo_service_digest": image,
                "regression": regression,
                "handrail_previews": previews,
            }
        # GitHub is read again by the delivery adapter. No provider response is substituted.
        from nexus.delivery import Inspection
        from nexus.delivery import github as read_ci

        payload = {
            "run_id": RUN,
            "source_sha": SHA,
            "mission_version": a["identity"]["version"],
        }
        from nexus.delivery import client

        # Query the provider directly. Discovery cannot stand in for a signed rollout.
        async with client() as external:
            response = await external.get(
                f"/repos/{REPO}/deployments", params={"sha": SHA, "per_page": 1}
            )
            results = response.raise_for_status().json()
            if not isinstance(results, list) or len(results) > 1:
                raise ValueError("Invalid deployment lookup")
            (OUT / "p14-discovery.json").write_text(
                encode(
                    {
                        "repository": REPO,
                        "source": SHA,
                        "observed": int(time.time()),
                        "latest_id": results[0]["id"] if results else None,
                        "qualifies": False,
                    }
                )
            )
            print("GitHub deployment candidate found:", bool(results), flush=True)
        ci = await read_ci(github, Inspection(**payload))
        assert ci["ci"] == "passed"
        subject = context(cfg, mid, m["plan_digest"], ci)

        def proof_for(key, kind, value, deployment=None, healthy=None):
            fields = {
                "subject": kind,
                "digest": value,
                "timestamp": built_at if kind == "build" else int(time.time()),
                "deployment": deployment,
                "healthy": healthy,
            }
            return {
                **fields,
                "signature": key.sign(encode({**subject, **fields}).encode()).hex(),
            }

        payload["build"] = proof_for(builder, "build", image)
        # The report describes the packaged Workflo service.
        fields = {**regression, "artifact": image, "timestamp": int(time.time())}
        statement = {
            "purpose": "nexus.regression.v1",
            "context": subject,
            "mission_version": payload["mission_version"],
            "result": "all_passed",
            "evidence": fields,
        }
        payload["regression"] = {
            **fields,
            "signature": qa_signer.sign(encode(statement).encode()).hex(),
        }
        raw, _ = await asyncio.wait_for(
            monitor.communicate((encode(subject) + "\n").encode()), timeout=15
        )
        if monitor.returncode:
            raise RuntimeError("Observer failed")
        payload["runtime"] = json.loads(raw)
        delivered = await request(root + "/delivery", payload)
        assert delivered["finding"] == "matched", delivered["finding"]
        print("GitHub and running Workflo source bundle matched", image, flush=True)
        for action, role in [("propose", "engineer"), ("review", "reviewer")]:
            a = await request(root + "/assessment")
            link = a["proposable_link"]
            await request(
                root + "/assessment/candidate",
                dict(
                    action=action,
                    facts_digest=a["facts_digest"],
                    **{
                        k: link[k]
                        for k in (
                            "affected_sha",
                            "candidate_sha",
                            "delivery_id",
                            "repository_id",
                            "attempt",
                        )
                    },
                ),
                role,
            )
        a = await request(root + "/assessment")
        assert a["relationship"] == "reviewed"

        # No observer pin is configured at startup. Reject feedback until verified.
        assert a["stage_guard"]["state"] == "unavailable"
        await request(
            root + "/records",
            {"action": "attach", "facts_digest": a["facts_digest"]},
            expected=409,
        )
        from nexus.stage_guard import subject
        from nexus.stage_sequence import initialize

        mailbox = Path(os.environ["NEXUS_KMS_REHEARSAL"])
        pin = mailbox / "trust.json"
        initialize(TMP / "sequences.db")
        os.environ.update(
            NEXUS_STAGE_PIN=str(pin),
            NEXUS_STAGE_FEED=str(mailbox),
            NEXUS_STAGE_LEDGER=str(TMP / "sequences.db"),
        )
        scope = subject(a)
        receipt = mailbox / (scope.split(":")[1] + ".json")
        (mailbox / "challenge").write_text(scope)
        for _ in range(180):
            if receipt.exists():
                break
            await asyncio.sleep(1)
        assert receipt.exists(), "KMS observer timed out"
        a = await request(root + "/assessment")
        assert a["stage_guard"]["state"] == "matched", a["stage_guard"]
        (OUT / "p16-trust.json").write_bytes(pin.read_bytes())
        await request(
            root + "/records", {"action": "attach", "facts_digest": a["facts_digest"]}
        )
        a = await request(root + "/assessment")
        assert a["record_set"]["counts"]["pending"] == 5
        print("P14 six native previews, five review slots", flush=True)
        await request(
            root + "/records",
            {"action": "agree", "slot": 1, "facts_digest": a["facts_digest"]},
            expected=403,
        )
        await browse(str(api.base_url), tokens, mid)
        packet = await request(root + "/records/export")
        from cryptography.exceptions import InvalidSignature

        from integration.verify_joined import verify

        graph = await request(root + "/incident-graph")
        checked = verify(
            graph, packet, a["identity"], public(signer), github.model_dump()
        )
        for changed in [
            dict(github.model_dump(), observer=public(Ed25519PrivateKey.generate())),
            dict(github.model_dump(), repository_id=1),
        ]:
            try:
                verify(graph, packet, a["identity"], public(signer), changed)
            except (InvalidSignature, ValueError):
                continue
            raise AssertionError("Untrusted provider accepted")
        assert checked["source"] == SHA
        assert a["regression"]["report"] == regression["report"]
        assert a["provider_verification"] == "unproven"
        (OUT / "p14-graph.json").write_text(encode(graph))
        end = verify_records(packet, signer.public_key(), a["identity"])
        assert end["record_set"]["counts"]["agree"] == 5
        assert not end["execution_allowed"] and end["qa"] == "unproven"
        assert (
            end["inspection_digest"] == a["inspection_digest"]
            and end["comparison"] == "matched"
        )
        # Remove the verification pin and confirm loss of trust blocks existing records.
        os.environ.pop("NEXUS_STAGE_PIN")
        blocked = await request(root + "/assessment")
        assert blocked["record_set"]["counts"]["stale"] == 5
        await request(
            root + "/records",
            {"action": "refresh", "slot": 1, "facts_digest": blocked["facts_digest"]},
            expected=409,
        )
        print("P16 revoked local observer pin blocked five records", flush=True)
        (OUT / "p14-journal.json").write_text(encode(packet))
        (OUT / "p14-public.hex").write_text(public(signer))
        (OUT / "p14-context.json").write_text(encode(a["identity"]))
        (OUT / "p14-delivery.json").write_text(
            encode({"delivery": delivered, "provider": github.model_dump()})
        )
        print("P14 authenticated native journey passed", flush=True)


async def browse(url, tokens, mid):
    child = await asyncio.create_subprocess_exec(
        "node",
        "integration/joined.mjs",
        stdin=-1,
        env={**node_environment(), "CHROME_PATH": os.environ["CHROME_PATH"]},
    )
    try:
        await asyncio.wait_for(
            child.communicate(
                encode({"url": url, "token": tokens["reviewer"], "mid": mid}).encode()
            ),
            75,
        )
        assert child.returncode == 0
    finally:
        if child.returncode is None:
            child.kill()
            await child.wait()


if __name__ == "__main__":
    TMP = Path(sys.argv[1]).resolve()
    LOCAL_OBSERVATION = sys.argv[2:] == ["--local-observation"]
    from integration.tier_stage import stage

    if not __debug__:
        raise RuntimeError("Qualification requires Python assertions")
    if LOCAL_OBSERVATION:
        OUT = Path(tempfile.mkdtemp(prefix="joined-local-", dir=ENGINES))
        with stage(TMP, OUT, prefix="p14") as routing:
            asyncio.run(main(routing))
        print("Native shadow observation complete. Independent QA and deployment unproven.")
        print("Local evidence:", OUT)
        sys.exit(0)
    from shutil import copyfile

    from integration.external_staging import verify as verify_external

    source = Path(os.environ["NEXUS_EXTERNAL_STAGE_EVIDENCE"])
    external = verify_external(source, now=int(time.time()))
    for name in ("p14-external.json", "p14-observed.zip"):
        copyfile(source / name, OUT / name)
    with stage(TMP, OUT, prefix="p14") as routing:
        routing.update(target="aws_lambda", external=external)
        asyncio.run(main(routing))
