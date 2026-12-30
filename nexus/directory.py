"""Restricted SCIM v2 profile. Pinned service credentials never act as humans."""

import json
import secrets
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import Header, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from nexus.canonical import digest, encode
from nexus.federation import hashed
from nexus.identity import audit, require, revoke, scoped

USER = "urn:ietf:params:scim:schemas:core:2.0:User"
GROUP = "urn:ietf:params:scim:schemas:core:2.0:Group"
PATCH = "urn:ietf:params:scim:api:messages:2.0:PatchOp"
External = Annotated[
    str, Field(min_length=1, max_length=255, pattern=r"^[^\x00-\x1f]+$")
]


class Wire(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Member(Wire):
    value: UUID


class User(Wire):
    schemas: tuple[Literal[USER]] = (USER,)
    externalId: External
    userName: External
    active: StrictBool = True


class Group(Wire):
    schemas: tuple[Literal[GROUP]] = (GROUP,)
    externalId: External
    displayName: External
    active: StrictBool = True
    members: list[Member] = Field(default_factory=list, max_length=200)


class Operation(Wire):
    op: Literal["add", "remove", "replace", "Add", "Remove", "Replace"]
    path: Literal["active", "members", "displayName", "userName"]
    value: StrictBool | External | list[Member]


class Patch(Wire):
    schemas: tuple[Literal[PATCH]] = (PATCH,)
    Operations: list[Operation] = Field(min_length=1, max_length=20)


async def find(db, kind, uid):
    if kind == "Users":
        row = await db.fetchrow(
            "SELECT id,directory_id,directory_name,active FROM nexus.users WHERE id=$1 AND directory_id IS NOT NULL",
            uid,
        )
        require(row, 404)
        return {
            "schemas": [USER],
            "id": str(uid),
            "externalId": row["directory_id"],
            "userName": row["directory_name"],
            "active": row["active"],
        }
    row = await db.fetchrow("SELECT * FROM nexus.directory_groups WHERE id=$1", uid)
    require(row, 404)
    links = await db.fetch(
        "SELECT member FROM nexus.directory_links WHERE group_id=$1 ORDER BY member",
        uid,
    )
    return {
        "schemas": [GROUP],
        "id": str(uid),
        "externalId": row["external_id"],
        "displayName": row["name"],
        "active": row["active"],
        "members": [{"value": str(x["member"])} for x in links],
    }


def apply_patch(old, body):
    for change in body.Operations:
        path = change.path
        require(path in old, 400)
        value = change.value
        op = change.op.lower()
        if path == "members":
            require(isinstance(value, list), 400)
            incoming = {str(m.value) for m in value}
            current = {m["value"] for m in old[path]}
            selected = {
                "replace": incoming,
                "add": current | incoming,
                "remove": current - incoming,
            }[op]
            require(len(selected) <= 200, 400)
            old[path] = [{"value": m} for m in sorted(selected)]
        else:
            require(op == "replace" and type(value) is type(old[path]), 400)
            old[path] = value
    return old


async def save(db, r, kind, uid, data):
    t = r.tenant
    ext = data["externalId"]
    require(ext.strip() == ext, 400)
    if kind == "Users":
        row = await db.fetchrow(
            "SELECT id,directory_id FROM nexus.users WHERE issuer=$1 AND subject=$2 FOR UPDATE",
            r.issuer,
            ext,
        )
        if row:
            require(not uid or row["id"] == uid, 409)
            require(uid or row["directory_id"] is None, 409)
            uid = row["id"]
            await db.execute(
                "UPDATE nexus.users SET active=$1,directory_id=$2,directory_name=$4 WHERE id=$3",
                data["active"],
                ext,
                uid,
                data["userName"],
            )
        else:
            require(not uid, 409)
            uid = uuid4()
            await db.execute(
                "INSERT INTO nexus.users VALUES($1,$2,$3,$4,$4,$5,$6)",
                t,
                uid,
                r.issuer,
                ext,
                data["userName"],
                data["active"],
            )
            await db.execute(
                "INSERT INTO nexus.memberships(tenant,member,role) VALUES($1,$2,'reader')",
                t,
                uid,
            )
            await db.execute(
                """UPDATE nexus.invitations SET consumed=clock_timestamp()
                      WHERE subject=$1 AND consumed IS NULL""",
                ext,
            )
        if not data["active"]:
            await revoke(db, uid)
    else:
        if uid:
            require(
                await db.fetchval(
                    """UPDATE nexus.directory_groups SET name=$1,active=$2
                WHERE id=$3 AND external_id=$4 RETURNING true""",
                    data["displayName"],
                    data["active"],
                    uid,
                    ext,
                ),
                409,
            )
        else:
            uid = uuid4()
            await db.execute(
                "INSERT INTO nexus.directory_groups VALUES($1,$2,$3,$4,$5)",
                t,
                uid,
                ext,
                data["displayName"],
                data["active"],
            )
        before = {
            x["member"]
            for x in await db.fetch(
                "SELECT member FROM nexus.directory_links WHERE group_id=$1", uid
            )
        }
        after = {UUID(x["value"]) for x in data["members"]} if data["active"] else set()
        require(
            len(after)
            == await db.fetchval(
                "SELECT count(*) FROM nexus.users WHERE id=ANY($1::uuid[]) AND directory_id IS NOT NULL",
                list(after),
            ),
            400,
        )
        await db.execute("DELETE FROM nexus.directory_links WHERE group_id=$1", uid)
        await db.executemany(
            "INSERT INTO nexus.directory_links VALUES($1,$2,$3)",
            [(t, uid, m) for m in after],
        )
        for m in before - after:
            await revoke(db, m)
    return uid


def install_directory(app, pool, config):
    def authenticate(req):
        value = req.headers.get("authorization", "")
        require(
            value.startswith("Bearer ")
            and 32 <= len(value[7:]) <= 512
            and not req.cookies,
            401,
        )
        credential = hashed(value[7:])
        r = next(
            (
                r
                for r in config.realms
                if secrets.compare_digest(r.scim_hash, credential)
            ),
            None,
        )
        require(r, 401)
        return r

    async def sync(req, kind, key, body, uid=None):
        r = authenticate(req)
        fingerprint = digest(
            [req.method, kind, str(uid), body.model_dump(mode="json") if body else None]
        )
        async with scoped(pool, r) as db:
            await db.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended($1,0))",
                "directory:" + str(r.tenant),
            )
            prior = await db.fetchrow(
                "SELECT * FROM nexus.directory_requests WHERE key_hash=$1", hashed(key)
            )
            if prior:
                require(prior["fingerprint"] == fingerprint, 409)
                return json.loads(prior["result"])
            if uid:
                old = await find(db, kind, uid)
                if body is None:
                    data = dict(old, active=False)
                elif isinstance(body, Patch):
                    data = apply_patch(old, body)
                else:
                    require(old["externalId"] == body.externalId, 409)
                    data = body.model_dump(mode="json")
            else:
                data = body.model_dump(mode="json")
            target = await save(db, r, kind, uid, data)
            result = await find(db, kind, target)
            await audit(
                db,
                r,
                "service:scim",
                "directory." + kind + "." + req.method,
                target=str(target),
                active=data["active"],
                request=fingerprint,
            )
            await db.execute(
                "INSERT INTO nexus.directory_requests VALUES($1,$2,$3,$4)",
                r.tenant,
                hashed(key),
                fingerprint,
                encode(result),
            )
            return result

    header = Header(alias="Idempotency-Key", pattern=r"^[!-~]{8,96}$")

    @app.post("/scim/v2/Users", status_code=201)
    async def create_user(req: Request, body: User, key: str = header):
        return await sync(req, "Users", key, body)

    @app.post("/scim/v2/Groups", status_code=201)
    async def create_group(req: Request, body: Group, key: str = header):
        return await sync(req, "Groups", key, body)

    @app.get("/scim/v2/{kind}/{uid}")
    async def get_record(req: Request, kind: Literal["Users", "Groups"], uid: UUID):
        async with scoped(pool, authenticate(req)) as db:
            return await find(db, kind, uid)

    @app.put("/scim/v2/{kind}/{uid}")
    async def replace(
        req: Request,
        kind: Literal["Users", "Groups"],
        uid: UUID,
        body: User | Group,
        key: str = header,
    ):
        require(isinstance(body, User) == (kind == "Users"), 400)
        return await sync(req, kind, key, body, uid)

    @app.patch("/scim/v2/{kind}/{uid}")
    async def modify(
        req: Request,
        kind: Literal["Users", "Groups"],
        uid: UUID,
        body: Patch,
        key: str = header,
    ):
        return await sync(req, kind, key, body, uid)

    @app.delete("/scim/v2/{kind}/{uid}", status_code=204)
    async def deactivate(
        req: Request, kind: Literal["Users", "Groups"], uid: UUID, key: str = header
    ):
        await sync(req, kind, key, None, uid)
        return Response(status_code=204)
