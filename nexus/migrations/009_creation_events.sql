-- The append-only first event predates the migration 002 timestamp default.
-- Resolve historical dates on read without rewriting audit records or bypassing RLS.
CREATE INDEX IF NOT EXISTS creation_events_by_time ON nexus.events
    (tenant, created_at DESC, mission DESC) INCLUDE (actor) WHERE seq=1;
CREATE INDEX IF NOT EXISTS history_scope ON nexus.missions (tenant,binding,id);
