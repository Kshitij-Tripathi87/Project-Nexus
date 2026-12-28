# Gate B hardware evidence handoff

**Current disposition: BLOCKED.** This local increment covers a fixed Workflo hardware fixture and the three Windows traces. Autonomous execution requires the full Gate B matrix and an independent release decision.

## Windows reproduction

At Workflo 9782c2bd62de38c40d6e1b94506ea85b807cd2df with the existing integration patch and Windows Python 3.12, reran the following from Nexus with a fresh pytest base directory and JUnit output.

~~~text
python -B -m pytest -p no:cacheprovider --basetemp NEW_TEMP --junitxml NEW_XML -q .engines/workflo/worker/tests/test_slice.py -k "manifest_digest_mismatch or guest_failure_axis or teardown_failure_is_visible"
~~~

| Case | Expected observation | Fresh slice report |
|---|---|---|
| test_slice_manifest_digest_mismatch_is_protocol_violation | Host rejects a mismatched manifest digest | provision_failed before manifest exchange |
| test_slice_guest_failure_axis_is_independent | Completed execution with failed guest QA | provision_failed before workload dispatch |
| test_slice_teardown_failure_is_visible_in_trust | Injected network cleanup failure appears in trust outcome | provision_failed before network setup |

All three reports contain the same host error: `slice aborted: AttributeError: module 'socket' has no attribute 'AF_UNIX'`. In worker/src/workflo_worker_host/slice.py:198, run_slice calls channel.listen before manager.provision_sandbox. In vsock_channel.py:181 the listener constructor accesses socket.AF_UNIX. The outer exception handler at slice.py:338 saves the error with the initial provision_failed status. Classification for each is **platform incompatibility**. The same tests passed in the earlier Ubuntu fixture comparison. Treat this JUnit and these reports as reproduction evidence. The retained historical short trace has a separate identity.

## Approved host procedure

Use a fresh, dedicated, approved disposable Linux machine with a console and a lab owner who can destroy it after failures. Record the approval reference, identity, kernel, architecture, CPU, cgroup and network policy, release pins and build provenance in the lab record. The fixture uses root, a fixed sandbox name and an unsigned test assignment. Run one instance at a time using synthetic inputs. Supply an isolated lab account environment and a trusted absolute PATH. Use a root-owned clean Workflo checkout of the pin above, a Python 3.12 virtual environment with the pinned worker-host, schema, pytest and dependencies, nft, Firecracker, jailer, KVM access and an approved guest kernel and runtime-equipped rootfs. The Nexus integration patch affects control-plane files outside this hardware fixture.

Prepare an independently approved SHA256SUMS file with exactly four lines, each containing lowercase SHA-256, two spaces, then the absolute path. Pin the actual firecracker and jailer selected by PATH and the two guest files. Keep all four artifacts, the checkout, dependencies, harness and configuration protected from concurrent changes throughout the run.

~~~bash
export WORKFLO_SLICE_KERNEL=/approved/images/vmlinux
export WORKFLO_SLICE_ROOTFS=/approved/images/workflo.ext4
export WORKFLO_SLICE_ROOTFS_READY=1
bash integration/run_gate_b.sh /approved/workflo /approved/SHA256SUMS /private/preflight preflight
bash integration/run_gate_b.sh /approved/workflo /approved/SHA256SUMS /private/hardware run
(cd /private/hardware && sha256sum -c SHA256SUMS)
~~~

Choose fresh output directories. Retain assessment.txt, junit.xml, lifecycle.json, pytest.log, runner.log, artifact-pins.txt, workflo-head.txt and SHA256SUMS. Keep raw tmp data restricted to the lab. On timeout or crash, quarantine and destroy the disposable host through the lab owner. Treat missing assessment or checksum files as an interrupted run. A zero exit in preflight records prerequisites only. The hardware run requires all three named tests, a real workload and all eight cleanup checks. The upstream test also checks the serial-log digest and observes the VMM exit.

Before signing Gate B, the independent reviewer must match files against external release pins and host approval, review signed assignment admission separately, verify lifecycle and teardown against independent host observations, and complete the ADR-0022 resource, cross-attempt, network, outage and recovery matrix. A successful fixed-fixture run is one input to that decision. No output from this harness grants execution authority.
