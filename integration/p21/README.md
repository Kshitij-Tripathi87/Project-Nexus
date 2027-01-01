# P21 · Multi-file inspection and shadow evidence

This opt-in path stacks on Nexus 8ac7f1f and consumes Workflo 36ce7e11fe5624881d7df4de074bb9877093ef3e. Use the P20 environment with a non-root Linux user, libseccomp.so.2, Chromium, PostgreSQL, SQLite 3.35+ and full Nexus history. Install the Workflo host dependencies from the matching checkout. Set WORKFLO_ROOT, PG_BIN and CHROME_PATH to absolute paths. From the Nexus root run

```sh
umask 077
unset NEXUS_P20_HOME
export NEXUS_P21_HOME="$(mktemp -d)"
export P19_SCREEN_DIR="$(mktemp -d)"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
npm ci
npm run build
bash integration/p19/qualify.sh
```

The launcher creates a disposable PostgreSQL cluster. Its replay test runs separately from the P21 local scheduler. The P21 home retains private development keys, signed files and the SQLite queue. Never publish that directory. Use an operator-owned local filesystem and a dedicated home per profile. Unset NEXUS_P21_HOME to disable the integration. Preserve the previous evidence directories during rollback.

## Trust and recovery

1. The trusted caller supplies the authenticated mission and plan. Session.enqueue keys work by tenant, workspace, project, environment, binding, mission and plan digest. A duplicate cannot extend its deadline. Session.attach claims the lease and processes that scope. Re-deliver the same trusted mission to recover an interrupted job. This is caller-driven scheduling on one host. There is no background fleet dispatcher.
2. The non-root planner installs a Linux syscall allowlist before parsing the request. Only two approved files and five examples enter the planner. Direct import references identify the caller. Workflo supports up to four distinct predicate edits across separate files. Nexus admits just the single known routing change and its pinned ZIP for this rehearsal. No repository scripts or generated arbitrary programs are run.
3. The separate reviewer process checks the proposal signature, reads tests independently from Git, reconstructs and checks the package, runs original and candidate tests, checks the candidate service and compares both services on eleven inputs. The reader validates the signed before/after map against a separate expectation. Proposer and reviewer keys still share an OS administrator.
4. The queue stores a receipt digest only on current, unexpired completion. An orphaned bundle alone cannot satisfy the API. Cancellation hides evidence on the next read. It does not kill a running child. Three attempts are permitted. Operators must investigate exhausted or expired jobs and supply a fresh plan. Offline verification via integration.p20.check is historical only.
5. The authenticated Evidence tab derives nodes from signed local proofs and the current mission assessment. A runtime digest match indicates byte identity only. Handrail records are related through the mission, never inferred from a passing test. Current deployment status, preview expiry and authorization remain with their existing authorities.

## Scope

See [local run](qualification.txt). Workflo tests cover a separate two-edit plan, real kernel denials and eight competing lease claimants. The source layer rebuilt twice with 55 files and SHA-256 35605d402fab96aeafdc96b3eb9db80e27ccce509ef0c77ab7207642044dc70c. This is a source overlay, not a qualified guest image.

No Firecracker execution, external deployment, live Handrail session, AWS access, independent key administration, cross-host recovery or external inference. Production execution and customer writes remain disabled.
