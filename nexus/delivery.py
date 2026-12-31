"""Bounded GitHub reads and independent, point-in-time deployment observations."""

import asyncio
import json
import os
import ssl
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import Header, Request
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field, model_validator

from nexus.canonical import digest, encode, sign

Number = Annotated[int, Field(gt=0, le=9007199254740991, strict=True)]
SHA = Annotated[str, Field(pattern=r"^[a-f0-9]{40}([a-f0-9]{24})?$")]
Hex = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class Closed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class GitHubSource(Closed):
    repository: str = Field(
        pattern=r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99}$"
    )
    repository_id: Number
    workflow_id: Number
    token_env: str | None = Field(
        default=None, pattern="^NEXUS_GITHUB_[A-Z0-9_]{1,60}_TOKEN$"
    )
    builder: Hex | None = None
    observer: Hex | None = None
    qa_key: Hex | None = None
    qa_plan_digest: str | None = Field(default=None, pattern=r"^sha256:[0-9a-f]{64}$")
    qa_suite: str | None = Field(default=None, pattern=r"^sha256:[0-9a-f]{64}$")
    deployment_environment: str | None = Field(
        default=None, pattern=r"^[A-Za-z0-9_.-]{1,64}$"
    )
    deployment_app_id: Number | None = None

    @model_validator(mode="after")
    def separate(self):
        if self.qa_plan_digest and not self.qa_key:
            raise ValueError("Plan qualification requires a pinned QA suite and signer")
        if bool(self.qa_key) != bool(self.qa_suite):
            raise ValueError("Pin both QA key and regression suite")
        if bool(self.deployment_environment) != bool(self.deployment_app_id):
            raise ValueError("Pin both deployment environment and GitHub App")
        keys = [key for key in (self.qa_key, self.builder, self.observer) if key]
        if len(keys) != len(set(keys)):
            raise ValueError("Independent key pins required")
        return self


class Proof(Closed):
    subject: Literal["build", "runtime"]
    digest: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    timestamp: Number
    deployment: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_.:-]{1,96}$")
    healthy: bool | None = Field(default=None, strict=True)
    signature: str = Field(pattern=r"^[a-f0-9]{128}$")


class ExternalStage(Closed):
    function: str = Field(pattern=r"^nexus-p14-staging-[0-9a-f]{8}$")
    version: str = Field(pattern=r"^[1-9][0-9]{0,9}$")
    region: Literal["ap-south-1"]
    package_digest: Hex
    report_digest: Hex
    observed_at: Number
    checks: Literal[9]


class TierRehearsal(Closed):
    """Supplemental staging observation, never an independent QA or release gate."""

    base_commit: Hex
    fixed_commit: Hex
    before_digest: Hex
    staged_digest: Hex
    test_digest: Hex
    before_report: Hex
    after_report: Hex
    failed_case: Literal["test_active_pro"]
    passed: Literal[8]
    target: Literal["loopback", "aws_lambda"]
    external: ExternalStage | None = None
    before: Literal["standard"]
    after: Literal["priority"]

    @model_validator(mode="after")
    def distinct(self):
        if (
            self.base_commit == self.fixed_commit
            or self.before_digest == self.staged_digest
            or self.before_report == self.after_report
        ):
            raise ValueError("Expected distinct application versions and reports")
        if (self.target == "aws_lambda") != (self.external is not None):
            raise ValueError("External observation and staging target must agree")
        return self


class Regression(Closed):
    routing: TierRehearsal | None = None
    suite: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    report: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    artifact: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    passed: Number
    timestamp: Number
    signature: str = Field(pattern=r"^[0-9a-f]{128}$")


def verify_regression(source, subject, body, now):
    qa = body.regression
    if not qa:
        return
    if (
        not source.qa_key
        or qa.suite != source.qa_suite
        or not body.build
        or qa.artifact != body.build.digest
        or not body.build.timestamp <= qa.timestamp <= now
    ):
        raise ValueError("QA binding mismatch")
    if (
        qa.routing
        and qa.routing.external
        and not 0 <= qa.timestamp - qa.routing.external.observed_at <= 900
    ):
        raise ValueError("External staging observation stale or future")
    signed = {
        "purpose": "nexus.regression.v1",
        "context": subject,
        "mission_version": body.mission_version,
        "result": "all_passed",
        "evidence": qa.model_dump(exclude={"signature"}, exclude_none=True),
    }
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(source.qa_key)).verify(
        bytes.fromhex(qa.signature), encode(signed).encode()
    )


def deployment_status(source, body, deployment, status, now):
    expected = source.deployment_environment
    if (
        not source.deployment_app_id
        or not expected
        or not body.runtime
        or not body.deployment_id
        or not body.build
        or body.runtime.healthy is not True
        or body.runtime.digest != body.build.digest
        or type(status.get("id")) is not int
        or not 0 < status["id"] <= 9007199254740991
        or type(deployment.get("id")) is not int
        or deployment["id"] != body.deployment_id
        or body.runtime.deployment != str(body.deployment_id)
        or deployment["sha"] != body.source_sha
        or deployment["environment"] != expected
        or status["environment"] != expected
        or status["state"] != "success"
        or status["deployment_url"]
        != f"https://api.github.com/repos/{source.repository}/deployments/{body.deployment_id}"
        or any(
            (row.get("performed_via_github_app") or {}).get("id")
            != source.deployment_app_id
            for row in (deployment, status)
        )
    ):
        raise ValueError("Deployment identity mismatch")
    completed = datetime.fromisoformat(status["created_at"])
    if (
        completed.tzinfo is None
        or not body.build.timestamp
        <= completed.timestamp()
        <= body.runtime.timestamp
        <= now
    ):
        raise ValueError("Invalid deployment chronology")
    return {
        "deployment_id": body.deployment_id,
        "status_id": status["id"],
        "app_id": source.deployment_app_id,
        "environment": expected,
        "completed_at": status["created_at"],
        "checked_at": now,
    }


class Inspection(Closed):
    source_sha: SHA
    run_id: Number
    pull_number: Number | None = None
    mission_version: Number
    build: Proof | None = None
    runtime: Proof | None = None
    regression: Regression | None = None
    deployment_id: Number | None = None


def client():
    return httpx.AsyncClient(
        base_url="https://api.github.com",
        verify=ssl.create_default_context(),
        proxy=os.getenv("NEXUS_GITHUB_PROXY"),
        trust_env=False,
        follow_redirects=False,
        timeout=httpx.Timeout(15, connect=5),
    )


async def github(source, body, installation_token=None):
    token = os.getenv(source.token_env) if source.token_env else installation_token
    if source.token_env and not token:
        raise ValueError("No credential")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    repo = source.repository
    async with client() as api:

        async def get(path):
            async with api.stream(
                "GET", f"/repos/{repo}/{path}", headers=headers
            ) as response:
                response.raise_for_status()
                data = bytearray()
                async for chunk in response.aiter_bytes(65536):
                    if len(data) + len(chunk) > 2_000_000:
                        raise ValueError("Provider response too large")
                    data.extend(chunk)
                return json.loads(data)

        run = await get(f"actions/runs/{body.run_id}")
        if (
            run["id"] != body.run_id
            or run["workflow_id"] != source.workflow_id
            or run["repository"]["id"] != source.repository_id
            or run["repository"]["full_name"].lower() != repo.lower()
            or run["head_repository"]["id"] != source.repository_id
            or run["head_sha"] != body.source_sha
            or type(run["run_attempt"]) is not int
            or run["run_attempt"] < 1
        ):
            raise ValueError("CI identity mismatch")
        commit = await get("commits/" + body.source_sha)
        if commit["sha"] != body.source_sha:
            raise ValueError("Commit mismatch")
        if body.pull_number:
            pr = await get(f"pulls/{body.pull_number}")
            if (
                pr["number"] != body.pull_number
                or pr["head"]["sha"] != body.source_sha
                or pr["base"]["repo"]["id"] != source.repository_id
                or pr["head"]["repo"]["id"] != source.repository_id
            ):
                raise ValueError("PR identity mismatch")
        ci = "pending"
        if run["status"] == "completed":
            ci = "passed" if run["conclusion"] == "success" else "failed"
        extra = {}
        if body.deployment_id:
            path = f"deployments/{body.deployment_id}"
            deployment = await get(path)
            statuses = await get(path + "/statuses?per_page=1")
            if not isinstance(statuses, list) or not statuses:
                raise ValueError("Missing deployment status")
            extra["provider_status"] = deployment_status(
                source,
                body,
                deployment,
                statuses[0],
                int(datetime.now(UTC).timestamp()),
            )
        return {
            **extra,
            "repository": repo,
            "repository_id": source.repository_id,
            "workflow_id": source.workflow_id,
            "source_sha": body.source_sha,
            "pull_number": body.pull_number,
            "run_id": body.run_id,
            "attempt": run["run_attempt"],
            "ci": ci,
        }


def source_pin(cfg):
    source = cfg.github.model_dump(exclude={"token_env"})
    for field in (
        "qa_key",
        "qa_suite",
        "qa_plan_digest",
        "deployment_environment",
        "deployment_app_id",
    ):
        if source.get(field) is None:
            source.pop(field, None)
    app = getattr(cfg, "github_app", None)
    if app:
        source["app"] = app.model_dump(exclude={"interval"})
    return digest(source)


def context(config, mid, plan, ci):
    return {
        "schema": "nexus.delivery.v1",
        **(
            {"source_pin": source_pin(config)}
            if getattr(config, "github_app", None)
            else {}
        ),
        **jsonable_encoder(config.scope),
        "binding": str(config.binding_id),
        "mission": str(mid),
        "plan_digest": plan,
        **{key: value for key, value in ci.items() if key != "provider_status"},
    }


def statement(subject, proof):
    return {**subject, **proof.model_dump(exclude={"signature"})}


def evaluate(source, subject, body, now):
    for role, proof, key in (
        ("build", body.build, source.builder),
        ("runtime", body.runtime, source.observer),
    ):
        if not proof:
            continue
        if not key or proof.subject != role:
            raise ValueError("Unexpected signer")
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
            bytes.fromhex(proof.signature), encode(statement(subject, proof)).encode()
        )
        if proof.timestamp > now or (
            role == "build"
            and (proof.deployment is not None or proof.healthy is not None)
        ):
            raise ValueError("Unexpected fields")
    verify_regression(source, subject, body, now)
    if subject["ci"] != "passed":
        return "ci_" + subject["ci"]
    if not body.build:
        return "build_missing"
    if not body.runtime:
        return "runtime_missing"
    if not body.runtime.deployment:
        return "deployment_missing"
    if (
        body.runtime.timestamp < body.build.timestamp
        or now - body.runtime.timestamp >= 300
    ):
        return "stale_observation"
    if body.runtime.digest != body.build.digest:
        return "artifact_mismatch"
    if body.runtime.healthy is not True:
        return "health_unconfirmed"
    return "matched"


def install_delivery(
    api, prefix, cfg, identity, result, Problem, access, signer, synthetic
):
    s = cfg.scope
    source = getattr(cfg, "github", None)
    base = "SELECT * FROM nexus.delivery WHERE tenant=$1 AND binding=$2 "

    def env():
        return {
            "project": getattr(cfg, "project_name", "Bound project"),
            "environment": getattr(cfg, "environment_name", "Bound environment"),
            "workspace": getattr(cfg, "workspace_name", "Bound workspace"),
            "scope": s,
            "binding_id": cfg.binding_id,
            "mode": "shadow",
            "enabled": cfg.enabled,
            "synthetic": synthetic,
            "source": source.model_dump(exclude={"token_env"}) if source else None,
        }

    def project(row):
        return {
            **json.loads(row["body"]),
            **{
                k: row[k]
                for k in (
                    "id",
                    "actor",
                    "mission",
                    "observed_at",
                    "plan_digest",
                    "mission_version",
                )
            },
        }

    async def mission(db, mid, *, snapshot=False):
        row = await db.fetchrow(
            """SELECT id,version,state FROM nexus.missions
               WHERE tenant=$1 AND binding=$2 AND id=$3"""
            + ("" if snapshot else " FOR SHARE"),
            s.tenant,
            cfg.binding_id,
            mid,
        )
        if not row:
            raise Problem(404, "MISSION_NOT_FOUND")
        plan = await db.fetchval(
            "SELECT digest FROM nexus.plans WHERE tenant=$1 AND mission=$2 ORDER BY revision DESC LIMIT 1",
            s.tenant,
            mid,
        )
        if not plan:
            raise Problem(409, "NO_PLAN")
        return {**dict(row), "plan_digest": plan}

    @api.get(prefix + "/environments")
    async def registry(req: Request, g=identity):
        async with access(g):
            return result(req, [env()])

    @api.get(prefix + "/deployments")
    async def history(req: Request, g=identity):
        async with access(g) as db:
            rows = await db.fetch(
                base + "ORDER BY observed_at DESC,id LIMIT 100",
                s.tenant,
                cfg.binding_id,
            )
            return result(req, [project(r) for r in rows])

    @api.post(prefix + "/missions/{mid}/delivery")
    async def refresh(
        req: Request,
        mid: UUID,
        body: Inspection,
        key: Annotated[UUID, Header(alias="Idempotency-Key")],
        g=identity,
    ):
        payload = body.model_dump()
        if body.regression:
            if body.regression.routing is None:
                payload["regression"].pop("routing", None)
            elif body.regression.routing.external is None:
                payload["regression"]["routing"].pop("external", None)
        for optional in ("deployment_id", "regression"):
            if payload[optional] is None:
                del payload[optional]
        fingerprint = digest([str(mid), payload])

        async def check(db):
            prior = await db.fetchrow(
                base + "AND actor=$3 AND request_key=$4",
                s.tenant,
                cfg.binding_id,
                g.actor,
                key,
            )
            if prior and prior["fingerprint"] != fingerprint:
                raise Problem(409, "KEY_REUSED")
            if prior:
                return project(prior)
            return None

        async with access(g, True) as db:
            if not source:
                raise Problem(409, "GITHUB_NOT_CONFIGURED")
            previous = await check(db)
            if previous:
                return result(req, previous)
            record = await mission(db, mid)
            if record["version"] != body.mission_version:
                raise Problem(409, "MISSION_CHANGED")
            observed_id = await db.fetchval(
                "SELECT id FROM nexus.delivery WHERE tenant=$1 AND binding=$2 AND mission=$3 ORDER BY observed_at DESC,id LIMIT 1",
                s.tenant,
                cfg.binding_id,
                mid,
            )
        try:
            async with asyncio.timeout(35):
                token = None
                if getattr(cfg, "github_app", None):
                    from nexus.integrations import authenticate

                    token = await authenticate(cfg)
                ci = await github(source, body, token)
        except (
            httpx.HTTPError,
            TimeoutError,
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            RecursionError,
        ):
            if observed_id:
                async with access(g, True) as db:
                    previous = await check(db)
                    if previous:
                        return result(req, previous)
                    if await mission(db, mid) == record:
                        await db.execute(
                            """INSERT INTO nexus.delivery_gaps(tenant,binding,delivery,actor)
                        VALUES($1,$2,$3,$4) ON CONFLICT DO NOTHING""",
                            s.tenant,
                            cfg.binding_id,
                            observed_id,
                            g.actor,
                        )
            raise Problem(502, "PROVIDER_UNCONFIRMED") from None
        subject = context(cfg, mid, record["plan_digest"], ci)
        async with access(g, True) as db:
            previous = await check(db)
            if previous:
                return result(req, previous)
            if await mission(db, mid) != record:
                raise Problem(409, "MISSION_CHANGED")
            try:
                finding = evaluate(
                    source, subject, body, int(datetime.now(UTC).timestamp())
                )
            except (ValueError, InvalidSignature):
                raise Problem(422, "INVALID_PROOF") from None
            data = {
                **payload,
                **ci,
                "finding": finding,
                "context": subject,
                "config_digest": source_pin(cfg),
            }
            row = await db.fetchrow(
                """INSERT INTO nexus.delivery
                (tenant,binding,mission,id,actor,request_key,fingerprint,mission_version,plan_digest,body)
                VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10) RETURNING *""",
                s.tenant,
                cfg.binding_id,
                mid,
                uuid4(),
                g.actor,
                key,
                fingerprint,
                body.mission_version,
                record["plan_digest"],
                encode(data),
            )
            return result(req, project(row))

    @api.get(prefix + "/missions/{mid}/incident-graph")
    async def graph(req: Request, mid: UUID, g=identity):
        async with access(g, snapshot=True) as db:
            m = await mission(db, mid, snapshot=True)
            row = await db.fetchrow(
                base + " AND mission=$3 ORDER BY observed_at DESC,id LIMIT 1",
                s.tenant,
                cfg.binding_id,
                mid,
            )
            delivery = project(row) if row else None
            from nexus.assessment import load
            from nexus.integrations import snapshot

            assessment = await load(db, cfg, mid, Problem)
            blocker = assessment["comparison"]
            sync = await snapshot(db, cfg, row["id"]) if row else None
            if sync and assessment["refresh"]:
                sync["drift"] = assessment["refresh"]["drift"]
            observed = await db.fetchval(
                "SELECT result FROM nexus.observations WHERE tenant=$1 AND mission=$2",
                s.tenant,
                mid,
            )
            obs = json.loads(observed) if observed else {}
            runs = await db.fetch(
                """SELECT a.id,a.body->>'capability' AS capability,a.body->>'status' AS status,
                a.body->>'plan_digest' AS plan_digest,r.decision FROM nexus.governance a
                LEFT JOIN nexus.trace_reviews r ON (r.tenant,r.binding,r.run_id)=(a.tenant,a.binding,a.id)
                WHERE a.tenant=$1 AND a.binding=$2 AND a.kind='agent-runs' AND a.body->>'mission_id'=$3
                AND a.body->>'consumed_grant' IS NOT NULL ORDER BY a.recorded_at DESC LIMIT 51""",
                s.tenant,
                cfg.binding_id,
                str(mid),
            )
            feedback = await db.fetchval(
                "SELECT detail->>'decision' FROM nexus.events WHERE tenant=$1 AND mission=$2 AND kind='shadow_reviewed' ORDER BY seq DESC LIMIT 1",
                s.tenant,
                mid,
            )
            data = jsonable_encoder(
                {
                    "environment": env(),
                    "mission": m,
                    "delivery": delivery,
                    "refresh": sync,
                    "finding": blocker,
                    "assessment": assessment,
                    "runs_truncated": len(runs) > 50,
                    "runs_limit": 50,
                    "workflo": obs.get("workflo", {}).get("status"),
                    "handrail": obs.get("handrail", {}).get("status"),
                    "feedback": feedback,
                    "runs": [dict(r) for r in runs[:50]],
                    "authority": "shadow_only",
                }
            )
            return result(
                req,
                sign(
                    {
                        "schema": "nexus.graph.v1",
                        "key_id": cfg.signing_id,
                        "record": data,
                        "record_digest": digest(data),
                        "issued_at": datetime.now(UTC).isoformat(),
                    },
                    signer,
                ),
            )
