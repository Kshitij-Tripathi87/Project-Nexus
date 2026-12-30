"""Server-authoritative organization membership, session and job checks."""

from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from fastapi import HTTPException

from nexus.api import Grant
from nexus.canonical import encode
from nexus.dispatch import permitted

Role = Literal[
    "org_admin",
    "platform_admin",
    "engineer",
    "reviewer",
    "auditor",
    "reader",
    "agent_operator",
]
ADMINS = {"owner", "org_admin"}
SYSTEM = "service:provisioner"


def require(ok, status=403, reason="Access denied"):
    if not ok:
        raise HTTPException(status, reason)


@asynccontextmanager
async def scoped(pool, realm):
    async with pool.acquire() as db, db.transaction():
        await db.execute("SELECT set_config('nexus.tenant',$1,true)", str(realm.tenant))
        yield db


async def require_legacy(pool, scope):
    async with scoped(pool, scope) as db:
        if await db.fetchval(
            "SELECT true FROM nexus.organizations WHERE tenant=$1", scope.tenant
        ):
            raise ValueError("Managed tenant requires session authentication")


async def audit(db, realm, actor, action, **detail):
    await db.execute(
        """INSERT INTO nexus.identity_audit(tenant,actor,action,detail)
        VALUES($1,$2,$3,$4)""",
        realm.tenant,
        str(actor),
        action,
        encode(detail),
    )


async def provision(pool, realm):
    t = realm.tenant
    async with scoped(pool, realm) as db:
        created = await db.fetchval(
            """INSERT INTO nexus.organizations(tenant,name)
              VALUES($1,$2) ON CONFLICT DO NOTHING RETURNING tenant""",
            t,
            realm.name,
        )
        if created:
            await db.execute(
                "INSERT INTO nexus.connections VALUES($1,$2,$3)",
                t,
                realm.issuer,
                realm.client_id,
            )
            owner = uuid4()
            await db.execute(
                "INSERT INTO nexus.users(tenant,id,issuer,subject) VALUES($1,$2,$3,$4)",
                t,
                owner,
                realm.issuer,
                realm.owner_subject,
            )
            await db.execute(
                "INSERT INTO nexus.memberships(tenant,member,role) VALUES($1,$2,'owner')",
                t,
                owner,
            )
            await audit(db, realm, SYSTEM, "organization.created", owner=str(owner))
        if not await db.fetchval(
            "SELECT true FROM nexus.connections WHERE tenant=$1 AND issuer=$2 AND client_id=$3",
            t,
            realm.issuer,
            realm.client_id,
        ):
            raise ValueError("Unreviewed connection change")
        for site in realm.sites:
            s = site.scope
            if not await db.fetchval(
                """SELECT true FROM nexus.bindings WHERE tenant=$1 AND id=$2 AND workspace=$3
                AND project=$4 AND environment=$5 AND revoked_at IS NULL""",
                t,
                site.binding_id,
                s.workspace,
                s.project,
                s.environment,
            ):
                raise ValueError("Missing verified binding")
            for kind, uid, parent, name in [
                ("workspace", s.workspace, None, site.workspace_name),
                ("project", s.project, s.workspace, site.project_name),
                ("environment", s.environment, s.project, site.environment_name),
            ]:
                added = await db.fetchval(
                    """INSERT INTO nexus.resources(tenant,id,parent,kind,name)
                    VALUES($1,$2,$3,$4,$5) ON CONFLICT DO NOTHING RETURNING id""",
                    t,
                    uid,
                    parent,
                    kind,
                    name,
                )
                if added:
                    await audit(
                        db, realm, SYSTEM, "resource.created", kind=kind, id=str(uid)
                    )
                if not await db.fetchval(
                    """SELECT true FROM nexus.resources WHERE id=$1 AND kind=$2
                      AND parent IS NOT DISTINCT FROM $3""",
                    uid,
                    kind,
                    parent,
                ):
                    raise ValueError("Resource identity conflict")


async def resolve_user(db, realm, subject):
    uid = await db.fetchval(
        "SELECT id FROM nexus.users WHERE issuer=$1 AND subject=$2",
        realm.issuer,
        subject,
    )
    if uid:
        return uid
    invite = await db.fetchrow(
        """UPDATE nexus.invitations SET consumed=clock_timestamp()
        WHERE subject=$1 AND consumed IS NULL AND expires>clock_timestamp() RETURNING *""",
        subject,
    )
    require(invite, 403, "No active membership or invitation")
    uid = uuid4()
    await db.execute(
        "INSERT INTO nexus.users(tenant,id,issuer,subject) VALUES($1,$2,$3,$4)",
        realm.tenant,
        uid,
        realm.issuer,
        subject,
    )
    await db.execute(
        """INSERT INTO nexus.memberships(tenant,member,role,environment)
        VALUES($1,$2,$3,$4)""",
        realm.tenant,
        uid,
        invite["role"],
        invite["environment"],
    )
    await audit(db, realm, uid, "invitation.accepted", invitation=str(invite["id"]))
    return uid


async def revoke(db, member):
    await db.execute(
        "UPDATE nexus.sessions SET revoked=clock_timestamp() WHERE member=$1 AND revoked IS NULL",
        member,
    )


async def session(db, realm, slot, lock=False):
    return await db.fetchrow(
        """SELECT s.member,s.environment,s.expires,s.step_until,m.role,m.environment AS bound,
        o.name,s.step_until>clock_timestamp() AS fresh
        FROM nexus.sessions s JOIN nexus.memberships m USING(tenant,member)
        JOIN nexus.users u ON u.tenant=m.tenant AND u.id=m.member
        JOIN nexus.organizations o ON o.tenant=s.tenant
        JOIN nexus.connections c ON c.tenant=s.tenant AND c.issuer=u.issuer
        WHERE s.token_hash=$1 AND s.tenant=$2 AND c.issuer=$3 AND c.client_id=$4
        AND s.revoked IS NULL AND s.expires>clock_timestamp() AND u.active AND m.active AND o.active
        AND (m.required_group IS NULL OR EXISTS (SELECT 1 FROM nexus.directory_links l
          JOIN nexus.directory_groups g ON g.id=l.group_id AND g.tenant=l.tenant
          WHERE l.member=s.member AND g.active AND g.id=m.required_group))
        """
        + (" FOR SHARE OF s,m,u" if lock else ""),
        slot,
        realm.tenant,
        realm.issuer,
        realm.client_id,
    )


async def sites(db, realm, member):
    if not member:
        return []
    rows = await db.fetch(
        """SELECT e.id FROM nexus.resources e
        JOIN nexus.resources p ON p.id=e.parent AND p.kind='project'
        JOIN nexus.resources w ON w.id=p.parent AND w.kind='workspace'
        WHERE e.kind='environment' AND e.active AND p.active AND w.active
        AND ($1::boolean OR e.id=$2)""",
        member["role"] in ADMINS,
        member["bound"],
    )
    available = {r["id"] for r in rows}
    return [
        site
        for site in realm.sites
        if site.enabled and site.scope.environment in available
    ]


def grant(member):
    role = member["role"]
    return Grant(
        actor=member["member"],
        audience="nexus.v1",
        role=role if role in ("reviewer", "engineer") else "reader",
        expires=member["expires"],
        step_up_until=member["step_until"],
    )


async def mission_access(db, realm, site, slot, lock=False):
    member = await session(db, realm, slot, lock)
    if (
        not member
        or member["environment"] != site.scope.environment
        or site not in await sites(db, realm, member)
    ):
        return None
    b = await db.fetchval(
        "SELECT true FROM nexus.bindings WHERE id=$1 AND revoked_at IS NULL",
        site.binding_id,
    )
    return grant(member) if b else None


class Authority:
    def __init__(self, realm, site, current):
        self.realm, self.site, self.current = realm, site, current

    async def job(self, db, mid, doc=None, actor=None, plan=None):
        if not self.current():
            return False
        slot = await db.fetchval(
            "SELECT token_hash FROM nexus.job_sessions WHERE mission=$1", mid
        )
        if not slot:
            return False
        g = await mission_access(db, self.realm, self.site, slot, True)
        if (
            not g
            or g.role != "reviewer"
            or not g.step_up_until
            or g.step_up_until <= datetime.now(UTC)
        ):
            return False
        if doc is None:
            return True
        return permitted(
            self.site.model_copy(update={"grants": {slot: g}}), doc, actor, mid, plan
        )
