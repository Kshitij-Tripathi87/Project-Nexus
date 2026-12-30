CREATE TABLE IF NOT EXISTS nexus.response_events(
 tenant uuid NOT NULL, binding uuid NOT NULL, stream uuid NOT NULL,
 version bigint NOT NULL CHECK(version>0), subject text NOT NULL,
 kind text NOT NULL, actor uuid, check_id uuid, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 body jsonb NOT NULL, PRIMARY KEY(tenant,binding,stream,version),
 UNIQUE(tenant,binding,check_id),
 FOREIGN KEY(tenant,binding) REFERENCES nexus.bindings(tenant,id),
 FOREIGN KEY(tenant,binding,check_id) REFERENCES nexus.integration_events(tenant,binding,id)
);
CREATE INDEX IF NOT EXISTS response_subject ON nexus.response_events(tenant,binding,subject,recorded_at DESC);
ALTER TABLE nexus.response_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.response_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_scope ON nexus.response_events;
CREATE POLICY tenant_scope ON nexus.response_events
 USING(tenant=nullif(current_setting('nexus.tenant',true),'')::uuid);
GRANT SELECT, INSERT ON nexus.response_events TO nexus_runtime;
