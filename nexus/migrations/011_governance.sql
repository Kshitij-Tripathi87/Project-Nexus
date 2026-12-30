CREATE TABLE IF NOT EXISTS nexus.governance (
    tenant uuid NOT NULL, binding uuid NOT NULL, kind text NOT NULL
        CHECK(kind IN ('agents','agent-runs','policies')),
    id uuid NOT NULL, revision integer NOT NULL CHECK(revision > 0),
    actor uuid NOT NULL, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    request_key uuid NOT NULL, fingerprint text NOT NULL, body jsonb NOT NULL,
    PRIMARY KEY(tenant,binding,kind,id,revision),
    UNIQUE(tenant,binding,request_key),
    FOREIGN KEY(tenant,binding) REFERENCES nexus.bindings(tenant,id),
    CHECK(kind='agents' OR revision=1)
);
CREATE UNIQUE INDEX IF NOT EXISTS governance_name ON nexus.governance
    (tenant,binding,kind,lower(body->>'name'),(body->>'version'))
    WHERE revision=1 AND kind <> 'agent-runs';
ALTER TABLE nexus.governance ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.governance FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_scope ON nexus.governance;
CREATE POLICY tenant_scope ON nexus.governance
    USING (tenant = nullif(current_setting('nexus.tenant',true),'')::uuid);
GRANT SELECT,INSERT ON nexus.governance TO nexus_runtime;
