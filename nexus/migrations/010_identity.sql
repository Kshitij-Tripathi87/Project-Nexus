-- Migration owner, one transaction. No unscoped identity lookup, including during login.
CREATE TABLE IF NOT EXISTS nexus.organizations(
 tenant uuid PRIMARY KEY, name text NOT NULL, active boolean NOT NULL DEFAULT true);
CREATE TABLE IF NOT EXISTS nexus.connections(
 tenant uuid PRIMARY KEY REFERENCES nexus.organizations, issuer text NOT NULL, client_id text NOT NULL,
 UNIQUE(tenant,issuer));
CREATE TABLE IF NOT EXISTS nexus.resources(
 tenant uuid REFERENCES nexus.organizations, id uuid NOT NULL, parent uuid,
 kind text NOT NULL CHECK(kind IN ('workspace','project','environment')), name text NOT NULL,
 active boolean NOT NULL DEFAULT true, PRIMARY KEY(tenant,id),
 FOREIGN KEY(tenant,parent) REFERENCES nexus.resources(tenant,id));
CREATE TABLE IF NOT EXISTS nexus.users(
 tenant uuid REFERENCES nexus.organizations, id uuid NOT NULL, issuer text NOT NULL,
 subject text NOT NULL, directory_id text, directory_name text, active boolean NOT NULL DEFAULT true,
 PRIMARY KEY(tenant,id), UNIQUE(tenant,issuer,subject), UNIQUE(tenant,directory_id),
 FOREIGN KEY(tenant,issuer) REFERENCES nexus.connections(tenant,issuer));
CREATE TABLE IF NOT EXISTS nexus.directory_groups(
 tenant uuid REFERENCES nexus.organizations, id uuid NOT NULL, external_id text NOT NULL,
 name text NOT NULL, active boolean NOT NULL, PRIMARY KEY(tenant,id), UNIQUE(tenant,external_id));
CREATE TABLE IF NOT EXISTS nexus.directory_links(
 tenant uuid NOT NULL, group_id uuid NOT NULL, member uuid NOT NULL, PRIMARY KEY(tenant,group_id,member),
 FOREIGN KEY(tenant,group_id) REFERENCES nexus.directory_groups(tenant,id),
 FOREIGN KEY(tenant,member) REFERENCES nexus.users(tenant,id));
CREATE TABLE IF NOT EXISTS nexus.memberships(
 tenant uuid NOT NULL, member uuid NOT NULL, active boolean NOT NULL DEFAULT true,
 role text NOT NULL CHECK(role IN ('owner','org_admin','platform_admin','engineer','agent_operator','reviewer','auditor','reader')),
 environment uuid, required_group uuid,
 PRIMARY KEY(tenant,member), FOREIGN KEY(tenant,member) REFERENCES nexus.users(tenant,id),
 FOREIGN KEY(tenant,environment) REFERENCES nexus.resources(tenant,id),
 FOREIGN KEY(tenant,required_group) REFERENCES nexus.directory_groups(tenant,id));
CREATE TABLE IF NOT EXISTS nexus.invitations(
 tenant uuid REFERENCES nexus.organizations, id uuid NOT NULL, subject text NOT NULL,
 role text NOT NULL, environment uuid NOT NULL, expires timestamptz NOT NULL,
 consumed timestamptz, PRIMARY KEY(tenant,id), FOREIGN KEY(tenant,environment) REFERENCES nexus.resources(tenant,id));
CREATE UNIQUE INDEX IF NOT EXISTS pending_invite ON nexus.invitations(tenant,subject) WHERE consumed IS NULL;
CREATE TABLE IF NOT EXISTS nexus.login_attempts(
 tenant uuid REFERENCES nexus.organizations, state_hash text NOT NULL, browser_hash text NOT NULL,
 nonce text NOT NULL, verifier text NOT NULL, expires timestamptz NOT NULL,
 PRIMARY KEY(tenant,state_hash));
CREATE TABLE IF NOT EXISTS nexus.sessions(
 tenant uuid NOT NULL, token_hash text NOT NULL, member uuid NOT NULL, environment uuid,
 expires timestamptz NOT NULL, step_until timestamptz, revoked timestamptz,
 PRIMARY KEY(tenant,token_hash), FOREIGN KEY(tenant,member) REFERENCES nexus.memberships(tenant,member),
 FOREIGN KEY(tenant,environment) REFERENCES nexus.resources(tenant,id));
CREATE TABLE IF NOT EXISTS nexus.job_sessions(
 tenant uuid NOT NULL, mission uuid NOT NULL, token_hash text NOT NULL,
 PRIMARY KEY(tenant,mission), FOREIGN KEY(tenant,mission) REFERENCES nexus.missions(tenant,id),
 FOREIGN KEY(tenant,token_hash) REFERENCES nexus.sessions(tenant,token_hash));
CREATE TABLE IF NOT EXISTS nexus.identity_audit(
 tenant uuid REFERENCES nexus.organizations, id uuid NOT NULL DEFAULT gen_random_uuid(),
 actor text NOT NULL, action text NOT NULL, detail jsonb NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(tenant,id));
CREATE TABLE IF NOT EXISTS nexus.directory_requests(
 tenant uuid REFERENCES nexus.organizations, key_hash text NOT NULL, fingerprint text NOT NULL,
 result jsonb NOT NULL, PRIMARY KEY(tenant,key_hash));
DO $$
DECLARE rel text;
BEGIN
 FOREACH rel IN ARRAY ARRAY['organizations','connections','resources','users','directory_groups','directory_links',
 'memberships','invitations','login_attempts','sessions','job_sessions','identity_audit','directory_requests']
 LOOP
  EXECUTE format('ALTER TABLE nexus.%I ENABLE ROW LEVEL SECURITY',rel);
  EXECUTE format('ALTER TABLE nexus.%I FORCE ROW LEVEL SECURITY',rel);
  IF NOT EXISTS(SELECT FROM pg_policies WHERE schemaname='nexus' AND tablename=rel AND policyname='tenant_scope') THEN
   EXECUTE format('CREATE POLICY tenant_scope ON nexus.%I USING (tenant=nullif(current_setting(''nexus.tenant'',true),'''')::uuid) WITH CHECK (tenant=nullif(current_setting(''nexus.tenant'',true),'''')::uuid)',rel);
  END IF;
  EXECUTE format('GRANT SELECT, INSERT ON nexus.%I TO nexus_runtime',rel);
 END LOOP;
END $$;
GRANT UPDATE(name) ON nexus.organizations TO nexus_runtime;
GRANT UPDATE(name,active) ON nexus.resources TO nexus_runtime;
GRANT UPDATE(active,directory_id,directory_name) ON nexus.users TO nexus_runtime;
GRANT UPDATE(name,active) ON nexus.directory_groups TO nexus_runtime;
GRANT UPDATE(active,role,environment,required_group) ON nexus.memberships TO nexus_runtime;
GRANT UPDATE(consumed) ON nexus.invitations TO nexus_runtime;
GRANT UPDATE(revoked,environment) ON nexus.sessions TO nexus_runtime;
GRANT DELETE ON nexus.login_attempts,nexus.directory_links TO nexus_runtime;
