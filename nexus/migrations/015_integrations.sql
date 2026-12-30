CREATE TABLE IF NOT EXISTS nexus.integration_events (
 tenant uuid NOT NULL, binding uuid NOT NULL, id uuid NOT NULL,
 kind text NOT NULL CHECK(kind IN ('hook','claim','check','request')),
 fingerprint text, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 body jsonb NOT NULL, PRIMARY KEY(tenant,binding,id),
 UNIQUE(tenant,binding,fingerprint),
 FOREIGN KEY(tenant,binding) REFERENCES nexus.bindings(tenant,id)
);
CREATE INDEX IF NOT EXISTS integration_recent ON nexus.integration_events(tenant,binding,kind,recorded_at DESC);
ALTER TABLE nexus.integration_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.integration_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_scope ON nexus.integration_events;
CREATE POLICY tenant_scope ON nexus.integration_events
 USING (tenant=nullif(current_setting('nexus.tenant',true),'')::uuid);
GRANT SELECT, INSERT ON nexus.integration_events TO nexus_runtime;
CREATE INDEX IF NOT EXISTS integration_by_delivery ON nexus.integration_events(tenant,binding,(body->>'delivery'),recorded_at DESC) WHERE kind='check';
