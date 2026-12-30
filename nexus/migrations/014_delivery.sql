CREATE TABLE IF NOT EXISTS nexus.delivery (
 tenant uuid NOT NULL, binding uuid NOT NULL, mission uuid NOT NULL,
 id uuid NOT NULL, actor uuid NOT NULL, request_key uuid NOT NULL,
 fingerprint text NOT NULL, mission_version bigint NOT NULL, plan_digest text NOT NULL,
 observed_at timestamptz NOT NULL DEFAULT clock_timestamp(), body jsonb NOT NULL,
 PRIMARY KEY(tenant,binding,id), UNIQUE(tenant,binding,actor,request_key),
 FOREIGN KEY(tenant,binding) REFERENCES nexus.bindings(tenant,id),
 FOREIGN KEY(tenant,mission) REFERENCES nexus.missions(tenant,id)
);
CREATE INDEX IF NOT EXISTS delivery_history ON nexus.delivery(tenant,binding,mission,observed_at DESC);
ALTER TABLE nexus.delivery ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.delivery FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_scope ON nexus.delivery;
CREATE POLICY tenant_scope ON nexus.delivery
 USING (tenant=nullif(current_setting('nexus.tenant',true),'')::uuid);
GRANT SELECT, INSERT ON nexus.delivery TO nexus_runtime;
