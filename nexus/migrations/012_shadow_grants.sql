CREATE TABLE IF NOT EXISTS nexus.read_grants (
    tenant uuid NOT NULL, binding uuid NOT NULL, id uuid NOT NULL,
    actor uuid NOT NULL, request_key uuid NOT NULL, fingerprint text NOT NULL,
    body jsonb NOT NULL, issued_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    closed_at timestamptz, outcome text CHECK(outcome IN ('revoked','consumed')), run_id uuid,
    PRIMARY KEY(tenant,binding,id), UNIQUE(tenant,binding,actor,request_key),
    CHECK((closed_at IS NULL) = (outcome IS NULL)),
    CHECK((run_id IS NOT NULL) = (outcome IS NOT DISTINCT FROM 'consumed')),
    FOREIGN KEY(tenant,binding) REFERENCES nexus.bindings(tenant,id)
);
ALTER TABLE nexus.read_grants ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.read_grants FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_scope ON nexus.read_grants;
CREATE POLICY tenant_scope ON nexus.read_grants
    USING (tenant = nullif(current_setting('nexus.tenant',true),'')::uuid);
GRANT SELECT,INSERT,UPDATE(closed_at,outcome,run_id) ON nexus.read_grants TO nexus_runtime;
CREATE OR REPLACE FUNCTION nexus.guard_read_grant() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.closed_at IS NOT NULL OR NEW.closed_at IS NULL THEN
        RAISE EXCEPTION 'Invalid grant closure';
    END IF;
    RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS close_once ON nexus.read_grants;
CREATE TRIGGER close_once BEFORE UPDATE ON nexus.read_grants
FOR EACH ROW EXECUTE FUNCTION nexus.guard_read_grant();
