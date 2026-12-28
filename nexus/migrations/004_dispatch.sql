-- A private, immutable grant per accepted shadow plan. Exclude from public event payloads.
CREATE TABLE IF NOT EXISTS nexus.dispatch_grants (
    tenant uuid NOT NULL,
    mission uuid NOT NULL,
    revision bigint NOT NULL,
    document jsonb NOT NULL,
    PRIMARY KEY (tenant,mission),
    FOREIGN KEY (tenant,mission,revision) REFERENCES nexus.plans(tenant,mission,revision)
);
ALTER TABLE nexus.dispatch_grants ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.dispatch_grants FORCE ROW LEVEL SECURITY;
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_policies WHERE schemaname='nexus' AND tablename='dispatch_grants' AND policyname='tenant_scope') THEN
        CREATE POLICY tenant_scope ON nexus.dispatch_grants
            USING (tenant=nullif(current_setting('nexus.tenant',true),'')::uuid)
            WITH CHECK (tenant=nullif(current_setting('nexus.tenant',true),'')::uuid);
    END IF;
END $$;
GRANT SELECT, INSERT ON nexus.dispatch_grants TO nexus_runtime;
