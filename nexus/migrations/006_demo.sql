-- No connection to an external target. A fresh synthetic namespace per mission.
CREATE TABLE IF NOT EXISTS nexus.demo_customers (
 tenant uuid NOT NULL, mission uuid NOT NULL, customer text NOT NULL CHECK(customer IN ('A','B','C','D','E')),
 tier text NOT NULL CHECK(tier IN ('standard','priority')), revision int NOT NULL CHECK(revision>0),
 PRIMARY KEY(tenant,mission,customer),
 FOREIGN KEY(tenant,mission) REFERENCES nexus.missions(tenant,id)
);
CREATE TABLE IF NOT EXISTS nexus.demo_receipts (
 tenant uuid NOT NULL, mission uuid NOT NULL, customer text NOT NULL, preview text NOT NULL,
 receipt uuid NOT NULL DEFAULT gen_random_uuid(), revision int NOT NULL,
 PRIMARY KEY(tenant,mission,customer), UNIQUE(tenant,receipt),
 FOREIGN KEY(tenant,mission,customer) REFERENCES nexus.demo_customers(tenant,mission,customer)
);
DO $$
DECLARE rel text;
BEGIN
 FOREACH rel IN ARRAY ARRAY['demo_customers','demo_receipts'] LOOP
   EXECUTE format('ALTER TABLE nexus.%I ENABLE ROW LEVEL SECURITY',rel);
   EXECUTE format('ALTER TABLE nexus.%I FORCE ROW LEVEL SECURITY',rel);
   IF NOT EXISTS (SELECT FROM pg_policies WHERE schemaname='nexus' AND tablename=rel AND policyname='tenant_scope') THEN
     EXECUTE format('CREATE POLICY tenant_scope ON nexus.%I USING (tenant=nullif(current_setting(''nexus.tenant'',true),'''')::uuid) WITH CHECK (tenant=nullif(current_setting(''nexus.tenant'',true),'''')::uuid)',rel);
   END IF;
   EXECUTE format('GRANT SELECT,INSERT ON nexus.%I TO nexus_runtime',rel);
 END LOOP;
END $$;
GRANT UPDATE(tier,revision) ON nexus.demo_customers TO nexus_runtime;
