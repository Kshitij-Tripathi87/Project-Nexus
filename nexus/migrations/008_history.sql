CREATE INDEX IF NOT EXISTS mission_history_by_creation
ON nexus.missions(tenant,binding,created_at DESC,id DESC);
