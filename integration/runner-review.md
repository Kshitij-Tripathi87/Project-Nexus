# NX-104 · Workflo host and runner review

Reviewed against 9782c2bd62de38c40d6e1b94506ea85b807cd2df. Paths below are relative to Workflo. The authority for gate names is docs/release/WORKFLO-PRODUCTION-READINESS-AND-BETA-EXIT-PLAN.md. CP means apps/control-plane and Host means worker/src/workflo_worker_host.

The v2 runner uses CP/app/api/dispatch.py for assignment, preflight, the locked attempt, lease generation, ordered reports and teardown. Host/control.py sends heartbeat, artifacts and completion through LeaseSession. A separate host acknowledgement completes cleanup. CP/app/services/dispatch_service.py manages the durable dispatch loop. Host/pytest_handler.py is the development Docker path. The strict host is Host/manager.py with firecracker_client.py, slice.py, network.py and vsock_channel.py. No new VM host or fallback was added.

| Gate | Inspected path or test anchor | Remaining qualification |
|---|---|---|
| G0 baseline | STATUS.md and pinned revision | Reconcile dated status with current release candidate |
| G1 contracts | packages/workflo-schema/src/workflo_schema/contracts/dispatch.py and CP/app/db/bootstrap_schema.py | Production migration and restore rehearsal |
| G2 tenancy | CP/app/api/v1/workspaces.py and CP/tests/test_agent_missions.py | Independent role and revocation review |
| G3 admission | Host/admission.py and CP/tests/test_runner_control.py | Protected source provider and policy provenance |
| G4 identity and dispatch | Host/control.py, CP/app/api/dispatch.py, worker/tests/test_lease_session.py | Multi-host failover and clock skew |
| G5 strict runtime | Host/manager.py, Host/firecracker_client.py and worker/tests/integration/test_kvm_boot.py | Linux KVM, cgroups, network and teardown probes on a qualified host |
| G6 QA | Host/pytest_handler.py, apps/worker-engine/src/workflo_worker/executor.py and worker/tests/test_pytest_handler.py | Connect independent host evidence to ingestion. Development QA remains an engine claim |
| G7 evidence | CP/app/services/agent_mission_service.py and CP/tests/test_agent_missions.py | Independent receipt verification, production storage and retention |
| G8 agents | CP/app/api/v2_missions.py and Host/agent_graph.py | Durable external graph recovery |
| G9 decisions | apps/worker-engine/src/workflo_worker/mission and model | Memory provenance and permission isolation |
| G10 environment | CP/app/core/startup_guards.py | Real deployment attestation and drift checks |
| G11 clients | apps/dashboard and apps/workflo-cli | Cross-client state parity |
| G12 operations | CP/app/db/durable.py and CP/app/services/dispatch_service.py | Fault drills and backup recovery |
| G13 review | SECURITY.md | Independent review outstanding |
| G14 staging | .github/workflows/linux-gate.yml | Staging qualification and explicit release authorization |

This map completes the local review task only. It does not certify the release gates.
