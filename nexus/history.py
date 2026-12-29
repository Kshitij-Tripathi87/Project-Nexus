"""Versioned, scoped keyset traversal over immutable creation events."""

from base64 import b64decode, urlsafe_b64encode
from typing import Literal
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from pydantic import AwareDatetime, BaseModel, ConfigDict

from nexus.canonical import digest

Order = Literal["uuid", "created_desc", "created_asc"]
DOMAIN = b"nexus.history.h1."


class Position(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    scope: str
    created: AwareDatetime | None
    mission: UUID

    def token(self, signer):
        payload = self.model_dump_json().encode()
        signed = signer.sign(DOMAIN + payload) + payload
        return "h1." + urlsafe_b64encode(signed).decode()

    @classmethod
    def decode(cls, token, signer, scope):
        if not token.startswith("h1."):
            raise ValueError
        raw = b64decode(token[3:], altchars=b"-_", validate=True)
        if urlsafe_b64encode(raw).decode() != token[3:]:
            raise ValueError
        try:
            signer.public_key().verify(raw[:64], DOMAIN + raw[64:])
        except InvalidSignature:
            raise ValueError from None
        pos = cls.model_validate_json(raw[64:])
        if pos.scope != scope:
            raise ValueError
        return pos


FILTER = """ FROM nexus.missions m
    WHERE m.tenant=$1 AND m.binding=$2
    AND ($3::text='' OR strpos(lower(m.intent),lower($3))>0 OR strpos(m.id::text,lower($3))>0
         OR strpos(replace(m.state,'_',' '),lower($3))>0)
    AND ($4::text='' OR m.state=$4)"""

# Only fixed fragments from this module enter SQL. Parameters include all user input.
PROJECTION = """
 SELECT p.*,
 (SELECT created_at FROM nexus.events WHERE tenant=p.tenant AND mission=p.mission_id
  ORDER BY seq DESC LIMIT 1) AS last_activity_at,
 EXISTS(SELECT 1 FROM nexus.observations o WHERE o.tenant=p.tenant AND o.mission=p.mission_id
     AND o.result->'handrail'->>'preview_digest' IS NOT NULL
     AND EXISTS(SELECT 1 FROM nexus.plans x WHERE x.tenant=p.tenant AND x.mission=p.mission_id
        AND x.revision=1 AND x.body->>'profile'='shadow.v1')) AS has_preview,
 EXISTS(SELECT 1 FROM nexus.events WHERE tenant=p.tenant AND mission=p.mission_id AND kind='shadow_reviewed') AS reviewed,
 EXISTS(SELECT 1 FROM nexus.attention WHERE tenant=p.tenant AND mission=p.mission_id) AS attention,
 (SELECT reason FROM nexus.attention WHERE tenant=p.tenant AND mission=p.mission_id
  ORDER BY raised_at,reason LIMIT 1) AS attention_reason,
 (SELECT detail->'investigation'->>'blocker' FROM nexus.events
  WHERE tenant=p.tenant AND mission=p.mission_id AND detail ? 'investigation'
  ORDER BY seq DESC LIMIT 1) AS blocker
 FROM page p ORDER BY p.ordinal"""


async def read_page(db, config, signer, order: Order, cursor, limit, query, stage):
    s = config.scope
    args = (s.tenant, config.binding_id, query, stage)
    scope = digest(
        [
            str(s.tenant),
            str(s.workspace),
            str(s.project),
            str(s.environment),
            str(config.binding_id),
            order,
            query,
            stage,
        ]
    )
    mid = created = None
    if order == "uuid":
        if cursor is not None:
            mid = UUID(cursor)
            if not await db.fetchval(
                "SELECT true FROM nexus.missions WHERE tenant=$1 AND binding=$2 AND id=$3",
                *args[:2],
                mid,
            ):
                raise LookupError
        sort = "m.id ASC"
        after = "($5::uuid IS NULL OR m.id>$5) AND $6::timestamptz IS NULL"
    else:
        if cursor is not None:
            position = Position.decode(cursor, signer, scope)
            mid, created = position.mission, position.created
        direction, op = ("DESC", "<") if order == "created_desc" else ("ASC", ">")
        sort = f"e.created_at {direction} NULLS LAST,m.id {direction}"
        after = f"""($5::uuid IS NULL OR
          ($6::timestamptz IS NOT NULL AND (e.created_at IS NULL OR (e.created_at,m.id) {op} ($6,$5))) OR
          ($6 IS NULL AND e.created_at IS NULL AND m.id {op} $5))"""
    sql = f"""WITH filtered AS (SELECT m.tenant,m.id,m.intent,m.version,m.state {FILTER}),
      page AS (SELECT m.tenant,m.id AS mission_id,m.intent,m.version,m.state,
                      e.actor AS owner_id,e.created_at,row_number() OVER (ORDER BY {sort}) AS ordinal
               FROM filtered m LEFT JOIN nexus.events e
               ON e.tenant=m.tenant AND e.mission=m.id AND e.seq=1
               WHERE {after} ORDER BY {sort} LIMIT $7)
      {PROJECTION}"""
    rows = await db.fetch(sql, *args, mid, created, limit + 1)
    data = [
        dict(r, project_id=s.project, environment_id=s.environment)
        for r in rows[:limit]
    ]
    for item in data:
        del item["ordinal"], item["tenant"]
    nxt = None
    if len(rows) > limit:
        last = data[-1]
        nxt = (
            str(last["mission_id"])
            if order == "uuid"
            else Position(
                scope=scope, created=last["created_at"], mission=last["mission_id"]
            ).token(signer)
        )
    total = await db.fetchval("SELECT count(*)" + FILTER, *args)
    return data, nxt, total
