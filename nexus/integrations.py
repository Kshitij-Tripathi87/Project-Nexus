"""Managed, read-only GitHub App integration. Notifications never supply evidence."""

import asyncio
import hashlib
import hmac
import json
import os
import time
from uuid import UUID, uuid4

import httpx
import jwt
from fastapi import HTTPException, Request

from nexus import delivery
from nexus.canonical import digest, encode
from nexus.identity import scoped

BASE = " FROM nexus.integration_events WHERE tenant=$1 AND binding=$2 "
PERMISSIONS = {
    key: "read" for key in ("actions", "contents", "deployments", "pull_requests")
}


def pins(site):
    return digest([site.github.model_dump(), site.github_app.model_dump()])


async def call(api, path, token, body=None):
    async with api.stream(
        "GET" if body is None else "POST",
        path,
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
        },
        json=body,
    ) as response:
        response.raise_for_status()
        data = bytearray()
        async for chunk in response.aiter_bytes(65536):
            if len(data) + len(chunk) > 524288:
                raise ValueError("Oversized provider response")
            data.extend(chunk)
        return json.loads(data)


async def authenticate(site):
    a = site.github_app
    if not a.installation_id:
        raise ValueError("Installation pending")
    now = int(time.time())
    try:
        token = jwt.encode(
            {"iss": str(a.app_id), "iat": now - 60, "exp": now + 300},
            os.environ[site.engine_prefix + "_APP_PEM"],
            algorithm="RS256",
        )
    except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("App key unavailable") from exc
    async with delivery.client() as api:
        info = await call(
            api, "/repos/" + site.github.repository + "/installation", token
        )
        if (info["app_id"], info["id"], info["app_slug"], info["suspended_at"]) != (
            a.app_id,
            a.installation_id,
            a.slug,
            None,
        ):
            raise ValueError("Unexpected installation")
        data = await call(
            api,
            f"/app/installations/{a.installation_id}/access_tokens",
            token,
            {"repository_ids": [site.github.repository_id], "permissions": PERMISSIONS},
        )
        permissions = data["permissions"]
        if not isinstance(data["token"], str) or not data["token"].isascii():
            raise ValueError("Malformed token")
        if (
            not data["token"]
            or any(permissions.get(k) != "read" for k in PERMISSIONS)
            or any(
                k not in {*PERMISSIONS, "metadata"} or v != "read"
                for k, v in permissions.items()
            )
            or [r["id"] for r in data["repositories"]] != [site.github.repository_id]
        ):
            raise ValueError("Unexpected token scope")
        return data["token"]


async def deployment(site, token):
    root = "/repos/" + site.github.repository + "/deployments"
    from urllib.parse import urlencode

    async with delivery.client() as api:
        items = await call(
            api,
            root
            + "?"
            + urlencode({"environment": site.github_app.environment, "per_page": 1}),
            token,
        )
        if not isinstance(items, list):
            raise TypeError("Invalid deployments")
        if not items:
            return {"state": "missing"}
        item = items[0]
        key = item["id"]
        if (
            type(key) != int
            or key <= 0
            or item["environment"] != site.github_app.environment
        ):
            raise ValueError("Unexpected deployment")
        statuses = await call(api, f"{root}/{key}/statuses?per_page=1", token)
        if not isinstance(statuses, list):
            raise TypeError("Invalid statuses")
        state = statuses[0]["state"] if statuses else "unknown"
        if state not in (
            "unknown",
            "success",
            "failure",
            "error",
            "inactive",
            "pending",
            "queued",
            "in_progress",
        ):
            raise ValueError("Unexpected status")
        import re

        if not re.fullmatch("[0-9a-f]{40}([0-9a-f]{24})?", item["sha"]):
            raise ValueError("Unexpected SHA")
        return {"deployment_id": key, "sha": item["sha"], "state": state}


def runtime_finding(row, ci):
    if row["attempt"] != ci["attempt"]:
        return "attempt_changed"
    if row["ci"] != ci["ci"] and ci["ci"] == "passed":
        return "new_proof_required"
    if ci["ci"] != "passed":
        return "ci_" + ci["ci"]
    if row["finding"] == "matched" and time.time() - row["runtime"]["timestamp"] > 300:
        return "stale_observation"
    return row["finding"]


async def observe(site, row):
    token = await authenticate(site)
    deployed = await deployment(site, token)
    result = {"provider": deployed, "connection": "verified", "drift": []}
    if row:
        body = json.loads(row["body"])
        check = delivery.Inspection(
            source_sha=body["source_sha"],
            run_id=body["run_id"],
            pull_number=body["pull_number"],
            mission_version=row["mission_version"],
            deployment_id=body.get("deployment_id"),
            runtime=body.get("runtime"),
        )
        ci = await delivery.github(site.github, check, token)
        result.update(
            ci=ci["ci"],
            attempt=ci["attempt"],
            source=ci["source_sha"],
            runtime=runtime_finding(body, ci),
        )
        if deployed.get("sha") and deployed["sha"] != ci["source_sha"]:
            result["drift"].append("revision_changed")
        if deployed["state"] != "success":
            result["drift"].append("deployment_" + deployed["state"])
        if (
            body.get("runtime")
            and deployed.get("deployment_id")
            and body["runtime"]["deployment"]
            != "github:" + str(deployed["deployment_id"])
        ):
            result["drift"].append("deployment_identity_changed")
        if result["runtime"] != "matched":
            result["drift"].append(result["runtime"])
    return result


def scope(site):
    return site.scope.tenant, site.binding_id


async def active(db, site):
    s = site.scope
    return site.enabled and await db.fetchval(
        """SELECT true FROM nexus.bindings
        WHERE tenant=$1 AND id=$2 AND workspace=$3 AND project=$4 AND environment=$5
        AND revoked_at IS NULL AND EXISTS (SELECT 1 FROM nexus.organizations WHERE tenant=$1 AND active FOR SHARE) AND 3=(SELECT count(*) FROM nexus.resources WHERE tenant=$1 AND id IN ($3,$4,$5) AND active) FOR SHARE""",
        *scope(site),
        s.workspace,
        s.project,
        s.environment,
    )


async def append(db, site, kind, body, key=None, fp=None):
    return await db.fetchval(
        """INSERT INTO nexus.integration_events(tenant,binding,id,kind,body,fingerprint)
        VALUES($1,$2,$3,$4,$5,$6) ON CONFLICT DO NOTHING RETURNING id""",
        *scope(site),
        key or uuid4(),
        kind,
        encode(body),
        fp,
    )


def hooks(app, config, pool):
    routes = {s.binding_id: s for r in config.realms for s in r.sites if s.github_app}

    @app.post("/hooks/github/{binding}", status_code=202)
    async def github_hook(binding: UUID, req: Request):
        site = routes.get(binding)
        if not site:
            raise HTTPException(404, "Unknown route")
        raw = await req.body()
        secret = os.getenv(site.engine_prefix + "_HOOK_SECRET", "").encode()
        sig = "sha256=" + hmac.new(secret, raw, hashlib.sha256).hexdigest()
        if len(secret) < 32 or req.headers.getlist("x-hub-signature-256") != [sig]:
            raise HTTPException(401, "Invalid webhook signature")
        try:
            packet = json.loads(raw)
            key = UUID(req.headers["x-github-delivery"])
            event = req.headers["x-github-event"]
            if event == "ping":
                return {"status": "pong"}
            if (
                event
                not in (
                    "workflow_run",
                    "deployment",
                    "deployment_status",
                    "pull_request",
                    "push",
                )
                or not site.github_app.installation_id
                or packet["installation"]["id"] != site.github_app.installation_id
                or packet["repository"]["id"] != site.github.repository_id
                or packet["repository"]["full_name"].lower()
                != site.github.repository.lower()
            ):
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            raise HTTPException(400, "Unexpected event") from None
        async with scoped(pool, site.scope) as db:
            if not await active(db, site):
                raise HTTPException(403, "Inactive")
            saved = await append(
                db, site, "hook", {"event": event}, key, hashlib.sha256(raw).hexdigest()
            )
        return {"status": "queued" if saved else "duplicate"}


async def recent(db, site, kind):
    return await db.fetchrow(
        "SELECT id,recorded_at,body,extract(epoch from clock_timestamp()-recorded_at)::float AS age"
        + BASE
        + "AND kind=$3 ORDER BY recorded_at DESC LIMIT 1",
        *scope(site),
        kind,
    )


async def target(db, site):
    return await db.fetchrow(
        """WITH newest AS (
      SELECT DISTINCT ON(d.mission) d.* FROM nexus.delivery d
      JOIN nexus.missions m ON (d.tenant,d.binding,d.mission,d.mission_version)=(m.tenant,m.binding,m.id,m.version)
      WHERE d.tenant=$1 AND d.binding=$2 AND m.state<>'cancelled'
      ORDER BY d.mission,d.observed_at DESC,d.id)
      SELECT n.*,extract(epoch FROM clock_timestamp()-c.seen)::float AS age FROM newest n LEFT JOIN LATERAL (
        SELECT max(recorded_at) AS seen FROM nexus.integration_events e
        WHERE e.tenant=n.tenant AND e.binding=n.binding AND e.kind='check' AND e.body->>'delivery'=n.id::text
      ) c ON true ORDER BY c.seen NULLS FIRST,n.observed_at DESC LIMIT 1""",
        *scope(site),
    )


async def tick(pool, site, current=lambda: True):
    """Claim one observation. A lost process can delay but cannot overwrite a later check."""
    from nexus.response import collect, escalate_due

    if not site.github_app or not site.github_app.installation_id or not current():
        return
    async with scoped(pool, site.scope) as db:
        if not await active(db, site):
            return
        await db.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended($1,0))",
            "app:" + str(site.binding_id),
        )
        await escalate_due(db, site)
        prior = await recent(db, site, "claim")
        trigger = "schedule"
        if prior and prior["age"] < 20:
            return
        row = await target(db, site)
        if prior:
            for kind in ("hook", "request"):
                signal = await recent(db, site, kind)
                if signal and signal["recorded_at"] > prior["recorded_at"]:
                    trigger = kind
                    break
            else:
                if (
                    row
                    and row["age"] is not None
                    and row["age"] < site.github_app.interval
                ):
                    return
                if (
                    not row
                    and prior["age"] < site.github_app.interval
                    and await db.fetchval(
                        "SELECT true" + BASE + "AND kind='check' AND body->>'claim'=$3",
                        *scope(site),
                        str(prior["id"]),
                    )
                ):
                    return
        claim = await append(db, site, "claim", {"trigger": trigger})
    try:
        async with asyncio.timeout(15):
            if row and json.loads(row["body"])["config_digest"] != delivery.source_pin(
                site
            ):
                result = {
                    "connection": "unconfirmed",
                    "drift": ["source_configuration_changed"],
                }
            else:
                result = await observe(site, row)
    except (
        httpx.HTTPError,
        TimeoutError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        RecursionError,
    ):
        result = {"connection": "unconfirmed", "drift": ["provider_unconfirmed"]}
    async with scoped(pool, site.scope) as db:
        await db.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended($1,0))",
            "app:" + str(site.binding_id),
        )
        if (
            not current()
            or not await active(db, site)
            or (await recent(db, site, "claim"))["id"] != claim
        ):
            return
        if row:
            latest = await db.fetchval(
                """SELECT d.id FROM nexus.delivery d JOIN nexus.missions m
                ON (d.tenant,d.binding,d.mission,d.mission_version)=(m.tenant,m.binding,m.id,m.version)
                WHERE d.tenant=$1 AND d.binding=$2 AND d.mission=$3 AND m.state<>'cancelled'
                ORDER BY d.observed_at DESC,d.id LIMIT 1 FOR SHARE OF m""",
                *scope(site),
                row["mission"],
            )
            if latest != row["id"]:
                return
            result.update(delivery=str(row["id"]), mission=str(row["mission"]))
        result.update(claim=str(claim), trigger=trigger, config=pins(site))
        check = await append(db, site, "check", result)
        await collect(db, site, check, result, row)
        return result


async def snapshot(db, site, delivery_id):
    if not getattr(site, "github_app", None):
        return None
    r = await db.fetchrow(
        "SELECT recorded_at,body,extract(epoch from clock_timestamp()-recorded_at)::float AS age"
        + BASE
        + "AND kind='check' AND body->>'delivery'=$3 ORDER BY recorded_at DESC LIMIT 1",
        *scope(site),
        str(delivery_id),
    )
    if not r:
        return {"drift": ["refresh_pending"]}
    data = json.loads(r["body"])
    if data["config"] != pins(site) or r["age"] > site.github_app.interval * 2:
        return {"drift": ["refresh_expired"]}
    return {**data, "checked_at": r["recorded_at"]}


def install(api, prefix, site, identity, access, result, Problem):
    a = getattr(site, "github_app", None)

    @api.get(prefix + "/integration-health")
    async def health(req: Request, g=identity):
        async with access(g) as db:
            if not a:
                return result(req, {"status": "not_configured"})
            latest = await recent(db, site, "check")
            hook = await recent(db, site, "hook")
            claim = await recent(db, site, "claim")
            manual = await recent(db, site, "request")
            queued = any(
                x and (not claim or x["recorded_at"] > claim["recorded_at"])
                for x in (manual, hook)
            )
            status = "pending" if a.installation_id else "installation_required"
            if latest and a.installation_id:
                status = json.loads(latest["body"])["connection"]
                if latest["age"] > a.interval * 2 or json.loads(latest["body"])[
                    "config"
                ] != pins(site):
                    status = "stale"
            rows = await db.fetch(
                "SELECT recorded_at,body"
                + BASE
                + "AND kind='check' ORDER BY recorded_at DESC LIMIT 30",
                *scope(site),
            )
            return result(
                req,
                {
                    "status": status,
                    "app": a,
                    "repository": site.github.repository,
                    "binding": site.binding_id,
                    "queued": queued,
                    "hook": hook
                    and {"at": hook["recorded_at"], **json.loads(hook["body"])},
                    "history": [
                        {"at": r["recorded_at"], **json.loads(r["body"])} for r in rows
                    ],
                },
            )

    @api.post(prefix + "/integration-refresh", status_code=202)
    async def enqueue(req: Request, g=identity):
        async with access(g, True) as db:
            if not a or not a.installation_id:
                raise Problem(409, "APP_NOT_CONFIGURED")
            previous = await recent(db, site, "request")
            if not previous or previous["age"] >= 20:
                await append(db, site, "request", {"actor": str(g.actor)})
            return result(req, {"status": "requested"})
