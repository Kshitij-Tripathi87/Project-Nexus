-- Run in a transaction as the dedicated migration owner. No default public grants.
CREATE SCHEMA IF NOT EXISTS nexus;
REVOKE ALL ON SCHEMA nexus FROM PUBLIC;
GRANT USAGE ON SCHEMA nexus TO nexus_runtime;

CREATE TABLE IF NOT EXISTS nexus.bindings (
    tenant uuid NOT NULL, id uuid NOT NULL, workspace uuid NOT NULL,
    project uuid NOT NULL, environment uuid NOT NULL,
    refs jsonb NOT NULL, digest text NOT NULL, revoked_at timestamptz,
    PRIMARY KEY (tenant,id), UNIQUE (tenant,digest)
);
CREATE TABLE IF NOT EXISTS nexus.missions (
    tenant uuid NOT NULL, id uuid NOT NULL, binding uuid NOT NULL,
    request_key text NOT NULL CHECK(length(request_key) BETWEEN 1 AND 128),
    intent text NOT NULL CHECK(length(intent) BETWEEN 1 AND 500),
    version bigint NOT NULL CHECK(version > 0),
    state text NOT NULL CHECK(state IN ('awaiting_plan','queued','observed','code_verified','cancelled','needs_review')),
    PRIMARY KEY (tenant,id), UNIQUE (tenant,request_key),
    FOREIGN KEY (tenant,binding) REFERENCES nexus.bindings(tenant,id)
);
CREATE TABLE IF NOT EXISTS nexus.plans (
    tenant uuid NOT NULL, mission uuid NOT NULL, revision bigint NOT NULL,
    digest text NOT NULL, body jsonb NOT NULL, expires_at timestamptz NOT NULL,
    PRIMARY KEY (tenant,mission,revision),
    FOREIGN KEY (tenant,mission) REFERENCES nexus.missions(tenant,id)
);
CREATE TABLE IF NOT EXISTS nexus.events (
    tenant uuid NOT NULL, mission uuid NOT NULL, seq bigint NOT NULL, actor uuid NOT NULL,
    kind text NOT NULL, detail jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant,mission,seq),
    FOREIGN KEY (tenant,mission) REFERENCES nexus.missions(tenant,id)
);
CREATE TABLE IF NOT EXISTS nexus.outbox (
    tenant uuid NOT NULL, mission uuid NOT NULL, revision bigint NOT NULL,
    state text NOT NULL CHECK(state IN ('ready','leased','done','cancelled','dead')),
    attempts int NOT NULL DEFAULT 0, lease uuid, available_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant,mission),
    FOREIGN KEY (tenant,mission,revision) REFERENCES nexus.plans(tenant,mission,revision),
    CHECK ((lease IS NOT NULL) = (state='leased'))
);
CREATE INDEX IF NOT EXISTS nexus_due ON nexus.outbox(tenant,available_at) WHERE state IN ('ready','leased');
CREATE TABLE IF NOT EXISTS nexus.observations (
    tenant uuid NOT NULL, mission uuid NOT NULL, result jsonb NOT NULL,
    PRIMARY KEY (tenant,mission),
    FOREIGN KEY (tenant,mission) REFERENCES nexus.missions(tenant,id),
    CHECK ((result->>'verdict') IS NOT DISTINCT FROM 'unverified')
);

DO $migration$
DECLARE rel text;
BEGIN
    FOREACH rel IN ARRAY ARRAY['bindings','missions','plans','events','outbox','observations']
    LOOP
        EXECUTE format('ALTER TABLE nexus.%I ENABLE ROW LEVEL SECURITY', rel);
        EXECUTE format('ALTER TABLE nexus.%I FORCE ROW LEVEL SECURITY', rel);
        IF NOT EXISTS (SELECT FROM pg_policies WHERE schemaname='nexus' AND tablename=rel AND policyname='tenant_scope') THEN
            EXECUTE format('CREATE POLICY tenant_scope ON nexus.%I
              USING (tenant = nullif(current_setting(''nexus.tenant'',true),'''')::uuid)
              WITH CHECK (tenant = nullif(current_setting(''nexus.tenant'',true),'''')::uuid)', rel);
        END IF;
        EXECUTE format('GRANT SELECT,INSERT ON nexus.%I TO nexus_runtime', rel);
    END LOOP;
END $migration$;
GRANT UPDATE(revoked_at) ON nexus.bindings TO nexus_runtime;
GRANT UPDATE(version,state) ON nexus.missions TO nexus_runtime;
GRANT UPDATE(state,attempts,lease,available_at) ON nexus.outbox TO nexus_runtime;
