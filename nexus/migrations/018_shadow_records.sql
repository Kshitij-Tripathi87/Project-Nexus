CREATE TABLE IF NOT EXISTS nexus.shadow_records (
 tenant uuid NOT NULL, binding uuid NOT NULL, mission uuid NOT NULL,
 plan_revision bigint NOT NULL, slot smallint NOT NULL CHECK (slot BETWEEN 1 AND 5),
 revision bigint NOT NULL CHECK(revision>0), proposal uuid NOT NULL,
 actor uuid NOT NULL, request_key uuid NOT NULL, fingerprint text NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(), body jsonb NOT NULL,
 PRIMARY KEY(tenant,binding,mission,plan_revision,slot,revision),
 UNIQUE(tenant,binding,actor,request_key,slot),
 FOREIGN KEY(tenant,binding) REFERENCES nexus.bindings(tenant,id),
 FOREIGN KEY(tenant,mission,plan_revision) REFERENCES nexus.plans(tenant,mission,revision)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_link_per_proposal ON nexus.shadow_records
 (tenant,binding,proposal) WHERE revision=1;
ALTER TABLE nexus.shadow_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.shadow_records FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_scope ON nexus.shadow_records;
CREATE POLICY tenant_scope ON nexus.shadow_records
 USING(tenant=nullif(current_setting('nexus.tenant',true),'')::uuid);
GRANT SELECT, INSERT ON nexus.shadow_records TO nexus_runtime;
