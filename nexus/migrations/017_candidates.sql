CREATE TABLE IF NOT EXISTS nexus.candidates (
 tenant uuid NOT NULL, binding uuid NOT NULL, mission uuid NOT NULL,
 revision bigint NOT NULL CHECK(revision>0), actor uuid NOT NULL,
 request_key uuid NOT NULL, fingerprint text NOT NULL, body jsonb NOT NULL,
 PRIMARY KEY(tenant,binding,mission,revision),
 UNIQUE(tenant,binding,actor,request_key),
 FOREIGN KEY(tenant,binding) REFERENCES nexus.bindings(tenant,id),
 FOREIGN KEY(tenant,mission) REFERENCES nexus.missions(tenant,id)
);
ALTER TABLE nexus.candidates ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.candidates FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_scope ON nexus.candidates;
CREATE POLICY tenant_scope ON nexus.candidates
 USING(tenant=nullif(current_setting('nexus.tenant',true),'')::uuid);
GRANT SELECT, INSERT ON nexus.candidates TO nexus_runtime;
CREATE INDEX IF NOT EXISTS check_delivery ON nexus.integration_events
 (tenant,binding,(body->>'delivery'),recorded_at DESC) WHERE kind='check';

-- A failed manual provider read invalidates the previous check without
-- manufacturing a new delivery or discarding its original signed proofs.
CREATE TABLE IF NOT EXISTS nexus.delivery_gaps (
 tenant uuid NOT NULL, binding uuid NOT NULL, delivery uuid NOT NULL,
 actor uuid NOT NULL, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant,binding,delivery),
 FOREIGN KEY(tenant,binding,delivery) REFERENCES nexus.delivery(tenant,binding,id)
);
ALTER TABLE nexus.delivery_gaps ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.delivery_gaps FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_scope ON nexus.delivery_gaps;
CREATE POLICY tenant_scope ON nexus.delivery_gaps
 USING(tenant=nullif(current_setting('nexus.tenant',true),'')::uuid);
GRANT SELECT, INSERT ON nexus.delivery_gaps TO nexus_runtime;
