CREATE TABLE IF NOT EXISTS nexus.trace_reviews (
 tenant uuid NOT NULL, binding uuid NOT NULL, run_id uuid NOT NULL,
 kind text NOT NULL DEFAULT 'agent-runs' CHECK (kind='agent-runs'),
 revision integer NOT NULL DEFAULT 1 CHECK(revision=1),
 reviewer uuid NOT NULL, decision text NOT NULL CHECK(decision IN ('agree','disagree')),
 record_digest text NOT NULL, reviewed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY (tenant,binding,run_id),
 FOREIGN KEY (tenant,binding,kind,run_id,revision)
 REFERENCES nexus.governance(tenant,binding,kind,id,revision)
);
ALTER TABLE nexus.trace_reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.trace_reviews FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_scope ON nexus.trace_reviews;
CREATE POLICY tenant_scope ON nexus.trace_reviews
 USING (tenant=nullif(current_setting('nexus.tenant',true),'')::uuid);
GRANT SELECT,INSERT ON nexus.trace_reviews TO nexus_runtime;
