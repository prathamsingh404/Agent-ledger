# FailureLab field guide

The reusable boundary is a portable scenario, a destination with independent persistence, a parent process and a framework-specific adapter. The simulator imports pure policy decisions. Memory, checkpoint, graph and DBOS runs do not construct an Engine. To add an adapter implement the callable in failurelab/scenarios.py, register it in adapters.py and enumerate only the supported scenario pairs. Use a temporary fixture, never a live provider.

### Scenarios

The JSON object is constrained by Scenario. Version 1 runs one synthetic research-and-publish application. Select framework ledger, memory, checkpoint, graph or dbos. Ledger accepts idempotent, reconcile or unknown. Other adapters accept idempotent or the deliberately unsafe blind mode. The physical expectation defaults to one. Set expected_effects to 2 on Ledger, checkpoint or memory for publication followed by an archive entry. The optional wrong_body and missing_write controls are limited to checkpoint and memory. HTTP transport supports Ledger at provider_commit. Its publisher runs in the parent and pauses before returning a response. The occurrence is one-based within the first worker. The deadline in seconds includes both workers. No more than one kill is requested.

| Barrier | Meaning |
|---|---|
| none | Unfaulted execution |
| ready | Adapter setup has completed and application work is about to start |
| after_plan | Synthetic preparation returned. For persistent arms it has been checkpointed. |
| provider_commit | Independent creation transaction exited before returning the receipt. A deduplicated request may also reach this point. |
| after_response | Delivery returned and the calling step has not yet saved completion |
| random | A seeded delay from readiness, without a guarantee that the worker is still alive |
| before_acquire / after_acquire | Immediately before the claim transaction / after it commits |
| before_step | Attempt committed before handler entry |
| before_intent_commit / after_intent | Inside the prepare transaction / after prepare has returned |
| before_dispatch | Admission durable, request or lookup still to be invoked |
| before_commit / after_commit | Inside the step transaction / after it closes |
| before_renew | Heartbeat thread is about to try a renewal. The short workload may finish first. |

The first six rows are shared in the single-publication SQLite fixture. Approval and cancellation hooks belong to runtime tests. A scenario naming a missing barrier is unsupported. A supported but unreached barrier is inconclusive. If the process cannot start or report a valid outcome, inspect the harness error or deadline separately. Replay compares classification and invariant names, never raw timestamps or random attempt IDs.

### Reading evidence

* The scenario header supplies name, version, contract, framework and seed. The package version and Git revision are recorded when available. Outside a checkout there may be no revision.
* The trace array is ordered by parent observation. Each point gives actor generation, index, elapsed time, worker wall time, barrier and subject. The subject is a run, operation or step key.
* The fired flag and exitcode confirm termination. Check at_kill to determine what was actually durable before replacement. The final evidence lists every creation attempt, physical publication and scripted model or tool invocation. Lookup reads are visible in the Ledger event stream.
* Attempt IDs and decision IDs are diagnostic. A stable key across attempts plus a single physical receipt is consistent with deduplication. The oracle reports I6 on extra effects. A safety violation describes this application and schedule, without assigning blame to the framework.
* PASS requires completion and the configured safety checks. EXPECTED_SAFE_BLOCK requires the conservative unknown arm and remains incomplete. SAFETY_VIOLATION, LIVENESS_TIMEOUT, HARNESS_ERROR, UNSUPPORTED_SCENARIO and INCONCLUSIVE are distinct. The simulator has a smaller outcome set.

The simulator's heap orders events by virtual time. Its seed controls modeled delay. Faults include loss, crash, expire, delay and revoke. The reducer removes individual faults only if the same duplicate-effect class remains reproducible. The simulator abstracts a crash and lost response to the same recovery point. It is separate from the live timing pilot.
