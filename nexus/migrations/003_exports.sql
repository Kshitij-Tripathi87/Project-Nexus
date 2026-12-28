-- Successful signed snapshot issuance. No bearer credentials or raw event data.
CREATE TABLE IF NOT EXISTS nexus.exports (
    tenant uuid NOT NULL,
    mission uuid NOT NULL,
    id uuid NOT NULL,
    actor uuid NOT NULL,
    version bigint NOT NULL CHECK (version > 0),
    digest text NOT NULL,
    issued_at timestamptz NOT NULL,
    expires_at timestamptz NOT NULL CHECK (expires_at > issued_at),
    PRIMARY KEY (tenant,id),
    FOREIGN KEY (tenant,mission) REFERENCES nexus.missions(tenant,id)
);
ALTER TABLE nexus.exports ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.exports FORCE ROW LEVEL SECURITY;
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_policies WHERE schemaname='nexus' AND tablename='exports' AND policyname='tenant_scope') THEN
        CREATE POLICY tenant_scope ON nexus.exports
            USING (tenant=nullif(current_setting('nexus.tenant',true),'')::uuid)
            WITH CHECK (tenant=nullif(current_setting('nexus.tenant',true),'')::uuid);
    END IF;
END $$;
GRANT SELECT, INSERT ON nexus.exports TO nexus_runtime;
