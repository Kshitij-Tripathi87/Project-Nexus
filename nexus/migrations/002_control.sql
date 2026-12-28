-- Additive upgrade. Run as nexus_owner in a transaction.
ALTER TABLE nexus.events ADD COLUMN IF NOT EXISTS event_id uuid NOT NULL DEFAULT gen_random_uuid();
CREATE UNIQUE INDEX IF NOT EXISTS nexus_event_identity ON nexus.events(tenant,event_id);
ALTER TABLE nexus.missions ADD COLUMN IF NOT EXISTS created_at timestamptz DEFAULT clock_timestamp();
ALTER TABLE nexus.outbox ADD COLUMN IF NOT EXISTS dispatching boolean NOT NULL DEFAULT false;
ALTER TABLE nexus.outbox ADD COLUMN IF NOT EXISTS worker uuid;
GRANT UPDATE(dispatching,worker) ON nexus.outbox TO nexus_runtime;
CREATE INDEX IF NOT EXISTS nexus_history ON nexus.missions(tenant,binding,id);

CREATE TABLE IF NOT EXISTS nexus.mission_steps (
 tenant uuid NOT NULL, mission uuid NOT NULL, revision bigint NOT NULL, step text NOT NULL,
 ordinal int NOT NULL, PRIMARY KEY(tenant,mission,revision,step),
 UNIQUE(tenant,mission,revision,ordinal),
 FOREIGN KEY(tenant,mission,revision) REFERENCES nexus.plans(tenant,mission,revision)
);
CREATE TABLE IF NOT EXISTS nexus.engine_refs (
 tenant uuid NOT NULL, mission uuid NOT NULL, engine text NOT NULL CHECK(engine IN ('workflo','handrail')),
 native_id uuid NOT NULL, PRIMARY KEY(tenant,mission,engine),
 UNIQUE(tenant,mission,engine,native_id),
 FOREIGN KEY(tenant,mission) REFERENCES nexus.missions(tenant,id)
);
CREATE TABLE IF NOT EXISTS nexus.evidence_refs (
 tenant uuid NOT NULL, mission uuid NOT NULL, engine text NOT NULL, digest text NOT NULL,
 PRIMARY KEY(tenant,mission,engine,digest),
 FOREIGN KEY(tenant,mission,engine) REFERENCES nexus.engine_refs(tenant,mission,engine)
);
CREATE TABLE IF NOT EXISTS nexus.attention (
 tenant uuid NOT NULL, mission uuid NOT NULL, reason text NOT NULL,
 raised_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant,mission,reason), FOREIGN KEY(tenant,mission) REFERENCES nexus.missions(tenant,id)
);
CREATE TABLE IF NOT EXISTS nexus.usage_ledger (
 tenant uuid NOT NULL, mission uuid NOT NULL, attempt integer NOT NULL CHECK(attempt>0),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant,mission,attempt), FOREIGN KEY(tenant,mission) REFERENCES nexus.missions(tenant,id)
);
CREATE TABLE IF NOT EXISTS nexus.idempotency (
 tenant uuid NOT NULL, scope_hash text NOT NULL, request_hash text NOT NULL,
 mission uuid NOT NULL, response jsonb NOT NULL, PRIMARY KEY(tenant,scope_hash),
 FOREIGN KEY(tenant,mission) REFERENCES nexus.missions(tenant,id)
);
CREATE TABLE IF NOT EXISTS nexus.inbox (
 tenant uuid NOT NULL, mission uuid NOT NULL, engine text NOT NULL, native_id uuid NOT NULL,
 event_id uuid NOT NULL, seq bigint NOT NULL CHECK(seq>0), event_digest text NOT NULL,
 envelope jsonb NOT NULL, received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant,engine,event_id), UNIQUE(tenant,mission,engine,seq),
 FOREIGN KEY(tenant,mission,engine,native_id) REFERENCES nexus.engine_refs(tenant,mission,engine,native_id)
);
CREATE TABLE IF NOT EXISTS nexus.deliveries (
 tenant uuid NOT NULL, event_id uuid NOT NULL, envelope jsonb NOT NULL,
 PRIMARY KEY(tenant,event_id), FOREIGN KEY(tenant,event_id) REFERENCES nexus.events(tenant,event_id)
);

DO $$
DECLARE rel text;
BEGIN
 FOREACH rel IN ARRAY ARRAY['mission_steps','engine_refs','evidence_refs','attention','usage_ledger','idempotency','inbox','deliveries']
 LOOP
  EXECUTE format('ALTER TABLE nexus.%I ENABLE ROW LEVEL SECURITY',rel);
  EXECUTE format('ALTER TABLE nexus.%I FORCE ROW LEVEL SECURITY',rel);
  IF NOT EXISTS (SELECT FROM pg_policies WHERE schemaname='nexus' AND tablename=rel AND policyname='tenant_scope') THEN
   EXECUTE format('CREATE POLICY tenant_scope ON nexus.%I USING (tenant=nullif(current_setting(''nexus.tenant'',true),'''')::uuid) WITH CHECK (tenant=nullif(current_setting(''nexus.tenant'',true),'''')::uuid)',rel);
  END IF;
  EXECUTE format('GRANT SELECT,INSERT ON nexus.%I TO nexus_runtime',rel);
 END LOOP;
END $$;
