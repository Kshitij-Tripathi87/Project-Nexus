-- I4: isolation evidence verification boundary. Run as nexus_owner in a transaction.
-- A mission cannot reach code_verified unless a fully verified isolation receipt
-- AND passing independent QA evidence are both recorded and bound to this mission.

-- The verified isolation evidence itself. The envelope holds the exact receipt
-- bytes' digest and the typed verification outcome. Expectations are NOT stored:
-- they live in trusted operator configuration, never beside the evidence.
CREATE TABLE IF NOT EXISTS nexus.isolation_receipts (
    tenant uuid NOT NULL,
    mission uuid NOT NULL,
    receipt_id text NOT NULL CHECK(length(receipt_id) BETWEEN 1 AND 128),
    run_id text NOT NULL CHECK(length(run_id) BETWEEN 1 AND 128),
    attempt_id text NOT NULL CHECK(length(attempt_id) BETWEEN 1 AND 128),
    sandbox_id text NOT NULL CHECK(length(sandbox_id) BETWEEN 1 AND 128),
    payload_digest text NOT NULL CHECK(payload_digest ~ '^sha256:[0-9a-f]{64}$'),
    qa_claim text NOT NULL CHECK(qa_claim IN ('pass','fail','inconclusive','not_evaluated')),
    verifier_key_id text NOT NULL CHECK(length(verifier_key_id) BETWEEN 1 AND 80),
    outcome text NOT NULL CHECK(outcome IN ('verified','rejected')),
    reason text,
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant, mission, receipt_id),
    FOREIGN KEY (tenant, mission) REFERENCES nexus.missions(tenant, id)
);
-- One verified receipt per (tenant, receipt_id) across ALL missions: a receipt
-- consumed by one mission can never authorize another (replay fence).
CREATE UNIQUE INDEX IF NOT EXISTS nexus_isolation_receipt_once
    ON nexus.isolation_receipts(tenant, receipt_id)
    WHERE outcome = 'verified';

-- Independent QA evidence bound to the same mission. Separate table, separate
-- axis: neither record alone can advance the mission.
CREATE TABLE IF NOT EXISTS nexus.qa_records (
    tenant uuid NOT NULL,
    mission uuid NOT NULL,
    report_digest text NOT NULL CHECK(report_digest ~ '^sha256:[0-9a-f]{64}$'),
    verdict text NOT NULL CHECK(verdict IN ('pass','fail','inconclusive')),
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant, mission),
    FOREIGN KEY (tenant, mission) REFERENCES nexus.missions(tenant, id)
);

ALTER TABLE nexus.isolation_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.isolation_receipts FORCE ROW LEVEL SECURITY;
ALTER TABLE nexus.qa_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE nexus.qa_records FORCE ROW LEVEL SECURITY;
DO $$
DECLARE rel text;
BEGIN
    FOREACH rel IN ARRAY ARRAY['isolation_receipts','qa_records']
    LOOP
        IF NOT EXISTS (SELECT FROM pg_policies WHERE schemaname='nexus' AND tablename=rel AND policyname='tenant_scope') THEN
            EXECUTE format('CREATE POLICY tenant_scope ON nexus.%I
              USING (tenant=nullif(current_setting(''nexus.tenant'',true),'''')::uuid)
              WITH CHECK (tenant=nullif(current_setting(''nexus.tenant'',true),'''')::uuid)', rel);
        END IF;
        EXECUTE format('GRANT SELECT,INSERT ON nexus.%I TO nexus_runtime', rel);
    END LOOP;
END $$;

-- The new terminal success state. Only code_verified records that both gates
-- passed; observed keeps its meaning (engines were read, verdict unverified).
ALTER TABLE nexus.missions DROP CONSTRAINT IF EXISTS missions_state_check;
ALTER TABLE nexus.missions ADD CONSTRAINT missions_state_check
    CHECK (state IN ('awaiting_plan','queued','observed','code_verified','cancelled','needs_review','demo_complete'));
