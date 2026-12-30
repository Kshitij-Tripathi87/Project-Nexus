"""Managed console boundary. No legacy bearer authentication or demo routes here."""

import asyncio
import secrets
from contextlib import asynccontextmanager
from typing import Literal
from uuid import UUID, uuid4

import asyncpg
import httpx
import jwt
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import Field

from nexus.api import Grant, Strict, build_api
from nexus.federation import Name, authorize, exchange, hashed
from nexus.identity import (
    ADMINS,
    Authority,
    Role,
    audit,
    mission_access,
    require,
    resolve_user,
    revoke,
    scoped,
    session,
    sites,
)

COOKIE = "__Host-nexus"
FLOW = "__Host-nexus-flow"
PREFIX = "/identity"


class SessionGrant(Grant):
    session_slot: str = Field(exclude=True, repr=False)

    @property
    def grant(self):
        return Grant(**self.model_dump())


class Selection(Strict):
    environment: UUID


class Rename(Strict):
    name: Name


class Resource(Rename):
    kind: Literal["workspace", "project", "environment"]
    parent: UUID | None = None


class Invitation(Selection):
    subject: str = Field(min_length=1, max_length=255, pattern=r"^[^\x00-\x1f]+$")
    role: Role


class Assignment(Selection):
    role: Role
    active: bool = Field(strict=True)
    required_group: UUID | None = None


def cookie(response, name, value, age):
    response.set_cookie(
        name, value, max_age=age, secure=True, httponly=True, samesite="lax", path="/"
    )


def managed_api(
    pool, config, clients, signer, oidc, current=lambda: True, console=True
):
    from nexus.directory import install_directory
    from nexus.runtime import mount_console

    app = FastAPI(
        title="Nexus managed identity",
        version="1",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    realms = {r.slug: r for r in config.realms}
    children = {}
    for realm in config.realms:
        for site in realm.sites:
            auth = Authority(realm, site, current)
            children[realm.tenant, site.scope.environment] = build_api(
                pool, site, clients[site.engine_prefix], signer, {}, managed=auth
            )

    @app.exception_handler(HTTPException)
    async def denied(req, exc):
        if req.url.path.startswith(
            "/identity/callback/"
        ) and "text/html" in req.headers.get("accept", ""):
            return RedirectResponse("/console/?denied=1", 303)
        return JSONResponse({"detail": exc.detail}, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def invalid(req, err):
        return JSONResponse({"detail": "Invalid request"}, 422)

    @app.exception_handler(asyncpg.IntegrityConstraintViolationError)
    async def conflict(req, err):
        return JSONResponse({"detail": "Resource conflict"}, 409)

    @app.middleware("http")
    async def boundary(req, call_next):
        try:
            if not current():
                return JSONResponse({"detail": "Configuration changed"}, 401)
            if req.method not in ("GET", "HEAD"):
                chunks = bytearray()
                async for data in req.stream():
                    if len(chunks) + len(data) > 65536:
                        return JSONResponse({"detail": "Request too large"}, 413)
                    chunks.extend(data)
                req._body = bytes(chunks)
            response = await call_next(req)
        except (asyncpg.PostgresError, TimeoutError, OSError):
            return JSONResponse({"detail": "Service unavailable"}, 503)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    def routing(req):
        raw = req.cookies.get(COOKIE, "")
        realm = realms.get(raw.partition(".")[0])
        require(realm and len(raw) < 160, 401, "Session required")
        require(not req.headers.get("authorization"))
        if req.method != "GET":
            require(
                req.headers.get("origin") == config.origin
                and req.headers.get("x-nexus-csrf") == hashed("csrf:" + raw)
            )
        return realm, hashed(raw)

    @asynccontextmanager
    async def human(req, admin=False):
        realm, slot = routing(req)
        async with scoped(pool, realm) as db:
            user = await session(db, realm, slot, req.method != "GET")
            require(user, 401, "Session expired or revoked")
            if admin:
                require(user["role"] in ADMINS)
                require(user["fresh"], 403, "Fresh MFA required")
            yield db, realm, slot, user

    @app.get("/identity/providers")
    async def providers():
        return [{"slug": r.slug, "name": r.name} for r in config.realms]

    def redirect_uri(realm):
        return config.origin + "/identity/callback/" + realm.slug

    @app.get("/identity/login/{slug}")
    async def login(slug: str, step: bool = False):
        realm = realms.get(slug)
        require(realm, 404)
        state, nonce, verifier, browser = [secrets.token_urlsafe(32) for _ in range(4)]
        async with scoped(pool, realm) as db:
            await db.execute(
                "DELETE FROM nexus.login_attempts WHERE expires<=clock_timestamp()"
            )
            require(
                await db.fetchval("SELECT count(*) FROM nexus.login_attempts") < 500,
                429,
            )
            await db.execute(
                """INSERT INTO nexus.login_attempts VALUES($1,$2,$3,$4,$5,
                clock_timestamp()+interval '5 minutes')""",
                realm.tenant,
                hashed(state),
                hashed(browser),
                nonce,
                verifier,
            )
        response = RedirectResponse(
            authorize(realm, redirect_uri(realm), state, nonce, verifier, step), 303
        )
        cookie(response, FLOW, browser, 300)
        return response

    @app.get("/identity/callback/{slug}")
    async def callback(req: Request, slug: str, state: str, code: str):
        realm = realms.get(slug)
        require(
            realm
            and 0 < len(state) < 100
            and 0 < len(code) < 4096
            and all(len(req.query_params.getlist(k)) == 1 for k in ("state", "code")),
            400,
        )
        async with scoped(pool, realm) as db:
            attempt = await db.fetchrow(
                """DELETE FROM nexus.login_attempts WHERE
                state_hash=$1 AND browser_hash=$2 AND expires>clock_timestamp() RETURNING *""",
                hashed(state),
                hashed(req.cookies.get(FLOW, "")),
            )
        require(attempt, 400, "Invalid or expired sign-in attempt")
        try:
            async with asyncio.timeout(12):
                subject, expiry, step = await exchange(
                    oidc, realm, redirect_uri(realm), code, attempt
                )
        except (
            jwt.PyJWTError,
            KeyError,
            ValueError,
            TypeError,
            httpx.HTTPError,
            TimeoutError,
            OverflowError,
        ):
            raise HTTPException(401, "Identity verification failed") from None
        raw = realm.slug + "." + secrets.token_urlsafe(32)
        old = req.cookies.get(COOKIE, "")
        previous = realms.get(old.partition(".")[0])
        if previous:
            async with scoped(pool, previous) as db:
                prior = await db.fetchval(
                    """UPDATE nexus.sessions SET revoked=clock_timestamp()
                    WHERE token_hash=$1 AND revoked IS NULL RETURNING member""",
                    hashed(old),
                )
                if prior:
                    await audit(db, previous, prior, "session.replaced")
        async with scoped(pool, realm) as db:
            member = await resolve_user(db, realm, subject)
            await db.execute(
                """INSERT INTO nexus.sessions(tenant,token_hash,member,expires,step_until)
                VALUES($1,$2,$3,to_timestamp($4),to_timestamp($5))""",
                realm.tenant,
                hashed(raw),
                member,
                expiry,
                step,
            )
            user = await session(db, realm, hashed(raw), True)
            require(user, 403, "Membership disabled")
            available = await sites(db, realm, user)
            if available:
                await db.execute(
                    "UPDATE nexus.sessions SET environment=$1 WHERE token_hash=$2",
                    available[0].scope.environment,
                    hashed(raw),
                )
            await audit(db, realm, member, "session.created", fresh=bool(step))
        response = RedirectResponse("/console/", 303)
        cookie(response, COOKIE, raw, 3600)
        cookie(response, FLOW, "", 0)
        return response

    @app.get("/identity/session")
    async def status(req: Request):
        async with human(req) as (db, r, _, user):
            allowed = await sites(db, r, user)
            visible = {
                uid
                for site in allowed
                for uid in (
                    site.scope.workspace,
                    site.scope.project,
                    site.scope.environment,
                )
            }
            resources = await db.fetch(
                "SELECT id,parent,kind,name,active FROM nexus.resources ORDER BY name,id"
            )
            return {
                "organization": user["name"],
                "slug": r.slug,
                "actor": user["member"],
                "role": user["role"],
                "expires": user["expires"],
                "step_until": user["step_until"],
                "issuer": r.issuer,
                "environment": user["environment"],
                "enabled": [site.scope.environment for site in allowed],
                "resources": [
                    dict(row)
                    for row in resources
                    if row["id"] in visible
                    or user["role"] in ADMINS | {"platform_admin"}
                ],
                "csrf": hashed("csrf:" + req.cookies[COOKIE]),
            }

    @app.post("/identity/logout")
    async def logout(req: Request):
        async with human(req) as (db, r, slot, user):
            await db.execute(
                "UPDATE nexus.sessions SET revoked=clock_timestamp() WHERE token_hash=$1",
                slot,
            )
            await audit(db, r, user["member"], "session.revoked")
        response = JSONResponse({"signed_out": True})
        cookie(response, COOKIE, "", 0)
        return response

    @app.post("/identity/select")
    async def select(req: Request, body: Selection):
        async with human(req) as (db, r, slot, user):
            require(
                any(
                    s.scope.environment == body.environment
                    for s in await sites(db, r, user)
                )
            )
            raw = r.slug + "." + secrets.token_urlsafe(32)
            await db.execute(
                """INSERT INTO nexus.sessions(tenant,token_hash,member,environment,expires,step_until)
                VALUES($1,$2,$3,$4,$5,$6)""",
                r.tenant,
                hashed(raw),
                user["member"],
                body.environment,
                user["expires"],
                user["step_until"],
            )
            await db.execute(
                "UPDATE nexus.sessions SET revoked=clock_timestamp() WHERE token_hash=$1",
                slot,
            )
            await audit(
                db,
                r,
                user["member"],
                "scope.selected",
                environment=str(body.environment),
            )
        response = JSONResponse({"selected": True})
        cookie(response, COOKIE, raw, 3600)
        return response

    @app.post("/identity/organization")
    async def setup(req: Request, body: Rename):
        async with human(req, True) as (db, r, _, user):
            require(user["role"] == "owner")
            await db.execute(
                "UPDATE nexus.organizations SET name=$1 WHERE tenant=$2",
                body.name,
                r.tenant,
            )
            await audit(db, r, user["member"], "organization.renamed")
            return {"name": body.name}

    @app.post("/identity/resources", status_code=201)
    async def resource(req: Request, body: Resource):
        async with human(req) as (db, r, _, user):
            require(user["role"] in ADMINS | {"platform_admin"})
            require(user["fresh"], 403, "Fresh MFA required")
            parent = {
                "workspace": None,
                "project": "workspace",
                "environment": "project",
            }[body.kind]
            if parent:
                require(
                    await db.fetchval(
                        "SELECT true FROM nexus.resources WHERE id=$1 AND kind=$2 AND active",
                        body.parent,
                        parent,
                    )
                )
            else:
                require(body.parent is None, 422)
            uid = uuid4()
            await db.execute(
                """INSERT INTO nexus.resources(tenant,id,kind,parent,name)
                VALUES($1,$2,$3,$4,$5)""",
                r.tenant,
                uid,
                body.kind,
                body.parent,
                body.name,
            )
            await audit(
                db, r, user["member"], "resource.created", kind=body.kind, id=str(uid)
            )
            return {"id": uid}

    @app.get("/identity/team")
    async def team(req: Request):
        async with human(req, True) as (db, _r, _, _user):
            return {
                "members": [
                    dict(x)
                    for x in await db.fetch("""SELECT u.id,u.subject,u.active AS provisioned,
                m.active,m.environment,m.role,m.required_group FROM nexus.users u
                JOIN nexus.memberships m ON m.member=u.id ORDER BY u.subject""")
                ],
                "invitations": [
                    dict(x)
                    for x in await db.fetch("""SELECT id,subject,role,environment,expires
                    FROM nexus.invitations WHERE consumed IS NULL AND expires>clock_timestamp()""")
                ],
                "groups": [
                    dict(x)
                    for x in await db.fetch(
                        "SELECT id,name FROM nexus.directory_groups WHERE active"
                    )
                ],
            }

    async def assignable(db, user, body):
        require(
            user["role"] == "owner"
            or body.role in ("reader", "engineer", "auditor", "agent_operator")
        )
        require(
            await db.fetchval(
                "SELECT true FROM nexus.resources WHERE id=$1 AND kind='environment' AND active",
                body.environment,
            )
        )

    @app.post("/identity/invitations", status_code=201)
    async def invite(req: Request, body: Invitation):
        async with human(req, True) as (db, r, _, user):
            await assignable(db, user, body)
            require(
                not await db.fetchval(
                    "SELECT true FROM nexus.users WHERE subject=$1", body.subject
                ),
                409,
            )
            await db.execute(
                """UPDATE nexus.invitations SET consumed=clock_timestamp()
                WHERE subject=$1 AND consumed IS NULL AND expires<=clock_timestamp()""",
                body.subject,
            )
            uid = uuid4()
            await db.execute(
                """INSERT INTO nexus.invitations VALUES($1,$2,$3,$4,$5,
                clock_timestamp()+interval '24 hours',NULL)""",
                r.tenant,
                uid,
                body.subject,
                body.role,
                body.environment,
            )
            await audit(
                db,
                r,
                user["member"],
                "invitation.created",
                id=str(uid),
                role=body.role,
                environment=str(body.environment),
            )
            return {"id": uid}

    @app.delete("/identity/invitations/{uid}")
    async def withdraw(req: Request, uid: UUID):
        async with human(req, True) as (db, r, _, user):
            row = await db.fetchval(
                """UPDATE nexus.invitations SET consumed=clock_timestamp()
                WHERE id=$1 AND consumed IS NULL RETURNING role""",
                uid,
            )
            require(row, 404)
            require(
                user["role"] == "owner"
                or row not in ("org_admin", "platform_admin", "reviewer")
            )
            await audit(db, r, user["member"], "invitation.withdrawn", id=str(uid))
            return {"withdrawn": True}

    @app.put("/identity/members/{uid}")
    async def assign(req: Request, uid: UUID, body: Assignment):
        async with human(req, True) as (db, r, _, user):
            await assignable(db, user, body)
            old = await db.fetchval(
                "SELECT role FROM nexus.memberships WHERE member=$1 FOR UPDATE", uid
            )
            require(old, 404)
            require(
                uid != user["member"]
                and old != "owner"
                and (
                    user["role"] == "owner"
                    or old not in ("org_admin", "platform_admin", "reviewer")
                )
            )
            if body.required_group:
                require(
                    await db.fetchval(
                        "SELECT true FROM nexus.directory_groups WHERE id=$1 AND active",
                        body.required_group,
                    )
                )
            await db.execute(
                """UPDATE nexus.memberships SET role=$1,environment=$2,active=$3,required_group=$4
                WHERE member=$5""",
                body.role,
                body.environment,
                body.active,
                body.required_group,
                uid,
            )
            await revoke(db, uid)
            await audit(
                db,
                r,
                user["member"],
                "membership.changed",
                member=str(uid),
                **body.model_dump(mode="json"),
            )
            return {"updated": True}

    @app.get("/identity/audit")
    async def events(req: Request):
        async with human(req) as (db, _r, _, user):
            require(user["role"] in ADMINS | {"auditor"} and user["fresh"])
            return [
                dict(x)
                for x in await db.fetch("""SELECT id,actor,action,detail,recorded_at FROM nexus.identity_audit
                ORDER BY recorded_at DESC,id DESC LIMIT 100""")
            ]

    install_directory(app, pool, config)
    if console:
        mount_console(app)

    async def mission(scope, receive, send):
        req = Request(scope)
        try:
            require(req.url.path.startswith("/nexus/v1/"), 404)
            realm, slot = routing(req)
            require(
                req.headers.get("x-nexus-csrf") == hashed("csrf:" + req.cookies[COOKIE])
            )
            async with scoped(pool, realm) as db:
                user = await session(db, realm, slot)
                require(user, 401, "Session expired or revoked")
                site = next(
                    (
                        s
                        for s in realm.sites
                        if s.scope.environment == user["environment"]
                    ),
                    None,
                )
                require(site)
                g = await mission_access(db, realm, site, slot)
                require(g)
                req.state.grant = SessionGrant(**g.model_dump(), session_slot=slot)
            child = children[realm.tenant, site.scope.environment]
        except HTTPException as exc:
            await JSONResponse(
                {
                    "error": {
                        "code": "SESSION_REVOKED"
                        if exc.status_code == 401
                        else "ACCESS_DENIED"
                    }
                },
                exc.status_code,
            )(scope, receive, send)
            return
        await child(scope, receive, send)

    from nexus.integrations import hooks

    hooks(app, config, pool)
    app.mount("/", mission)
    return app
