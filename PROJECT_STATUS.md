## Phase 0 / Scope

2026-12-15 at a2e5529

**Objective and research.** Investigate overlap and host constraints. See docs/research and ADRs 1–2.

**Implementation and decisions.** Select local SQL transactions, explicit plans and the LangGraph adapter.

**Tests, experiments and evidence.** Inspected Python, SQLite and WSL versions, resolved uv.lock and installed test extras. No correctness runs yet.

**Known failures, assumptions and outstanding scope.** Ubuntu disk missing, Docker unavailable. External API semantics untested.

**Review.** Exact barriers already exist. A separate destination can disprove a journal-only success. Avoid extra services until this works.

**Next milestone.** Restartable sequential plans.

## Phase 1 / Durable plans

2026-12-15 at 37e353d

**Objective and research.** Verify interrupted sequences against SQLite transaction and backup docs in ADR 2.

**Implementation and decisions.** CLI, plan hash, per-step results, ordered checksummed journal and recovery validation.

**Tests, experiments and evidence.** Windows pytest 5 passed. Child kill on each side of commit gave two attempts before commit versus one after. Backup, corruption and lock rollback checked.

**Known failures, assumptions and outstanding scope.** One coordinator clock. Commit callback is instrumentation only. No external protection yet.

**Review.** DB reopen and child exit corroborate callbacks. Hashes do not authenticate state. State rows avoid a second replay language.

**Next milestone.** External outcomes.

## Phase 2 / External outcomes

2026-12-15 at 6aaf7e7

**Objective and research.** Review key retention and late arrivals in ADR 3.

**Implementation and decisions.** Intent and receipt transactions, pure policy, separate SQL oracle, local atomic writes.

**Tests, experiments and evidence.** 10 tests passed on Windows and WSL2. Three additional Windows kills produced one keyed effect, one blocked unknown and two unsafe effects.

**Known failures, assumptions and outstanding scope.** Synthetic provider only. Retries still need a budget. In-flight senders can outlive a lease.

**Review.** Actual publications survive process exit. Lost response is a separate exception test. A later rejection never clears prior uncertainty. No global exactly-once claim.

**Next milestone.** Fenced queue and retry limits.

## Phase 3 / Coordination

2026-12-15 at 12c787d

**Objective and research.** Revisited Kleppmann and SQLite locking, AWS Builders Library Timeouts retries and backoff with jitter, Python 3.12 threading docs.

**Implementation and decisions.** FIFO by due then creation. Each claim advances epoch. Heartbeats and optional jitter. Bounded poll concurrency.

**Tests, experiments and evidence.** 17 Windows tests passed including 12 contenders, forced takeover, rejected epoch 1 after epoch 2 commit, long response renewal, shutdown and exhaustion.

**Known failures, assumptions and outstanding scope.** Clock jumps, adapter stalls and remote calls outside the fence remain. Database unavailable means no progress.

**Review.** Direct stale commit tried against actual SQL state. Older worker can still send remotely. Polling is enough for one host. Dependencies unchanged.

**Next milestone.** Durable controls and workloads.

## Phase 4 / Agent controls

2026-12-15 at 063b83e

**Objective and research.** Consulted model and interrupt references in docs/research/controls.md.

**Implementation and decisions.** Persist grants, timers and model results. Admit cancellation by transaction order. Registered synthetic toolkit and local chat client.

**Tests, experiments and evidence.** 31 WSL tests passed plus Windows offline approval kill. A second process voted, all five prior model/tool calls remained single and the report appeared once.

**Known failures, assumptions and outstanding scope.** Ollama unexecuted. Local identity is asserted. Tool timeout checks elapsed duration and cannot interrupt trusted Python.

**Review.** A remote call admitted before cancellation may still finish. Check actual counts, not prompt reproducibility. Compensation adds an independently approved record.

**Next milestone.** FailureLab scenarios and independent checks.

## Phase 5 / FailureLab

2026-12-15 at ef4ca74

**Objective and research.** Rechecked Agent Durability Lab triad, Antithesis docs and CPython multiprocessing kill semantics.

**Implementation and decisions.** Scenario validation, virtual heap, simulator-only reduction, pipe acknowledgements, parent kill and provider oracle. B0 memory and B1 checkpoints.

**Tests, experiments and evidence.** 50 simulated seeds checked on Windows. Six Linux process tests passed with both unsafe controls detected, safe blocking, replay and a missed barrier labelled inconclusive.

**Known failures, assumptions and outstanding scope.** Schedule replay preserves configuration only. No OS determinism. Provider is a second file. Container environment unavailable.

**Review.** Independent effects observed before restart. Missing barriers never pass. Only synthetic inputs enter traces. Simulated reductions establish duplicate count equivalence alone.

**Next milestone.** Framework adapter.

## Phase 6 / Established comparison

2026-12-15 at d13a7b1

**Objective and research.** Reviewed LangGraph persistence, SQLite saver reference and issue scope in ADR 4.

**Implementation and decisions.** LangGraph 1.3.3, saver 3.2.0, persistent thread and split research and publication nodes.

**Tests, experiments and evidence.** Two WSL2 integration cases passed. Both sent twice, physical totals one keyed and two blind. Three preparation calls in each, keyed evidence equals Ledger.

**Known failures, assumptions and outstanding scope.** Only matched application barriers. No evidence about distributed deployments. Different persistence granularity.

**Review.** The unsafe application is a control. Local saver justified by service-free comparison. Matching receipts and fingerprints support workload equivalence.

**Next milestone.** Generated transition checks and finite state search.

## Phase 7 / Advanced checks

2026-12-15 at 58be09b

**Objective and research.** Reviewed Hypothesis stateful testing, TLA+ tools, Python futures and HTTP server documentation.

**Implementation and decisions.** Explicit BFS reference, generated action tests, retention and visibility cases, parallel mock reads, loopback server. Bind destination identity before dispatch.

**Tests, experiments and evidence.** 60 tests passed on WSL2. Ruff and mypy passed. models/evidence.json records 84 keyed and 60 unkeyed states plus four failing policies.

**Known failures, assumptions and outstanding scope.** No proof of implementation refinement, PostgreSQL, hostile adapters or container execution. Path identity assumes stable underlying storage.

**Review.** Review exposed risk I5 when workers change destination. Fixed with persisted target digest and test_adapter_change. Artificial failures expose model weaknesses, and HTTP tests exercise a real socket. No added runtime dependencies.

**Next milestone.** Freeze and measure.

## Phase 8 / Experimental campaign

2026-12-15 at 59c5e24

**Objective and research.** Frozen design fb6bd20, measured clean commit 17bd2d0. Protocol in docs/methodology.md.

**Implementation and decisions.** Paired process trials plus worker batches and takeover. Separate warmups, unique raw folder and independent verifier.

**Tests, experiments and evidence.** WSL2 verifier passed. 60 measured trials, 40 passes, 14 violations in unsafe controls, 4 safe blocks and 2 inconclusive. 96 batch jobs completed, 4 stale writes rejected.

**Known failures, assumptions and outstanding scope.** Warm caches, synthetic workload, n=4. Cold process times include import overhead. Two missed random injections. Initial cross-volume clone failed before execution, retried using a local copy without hardlinks.

**Review.** No framework bug inferred. Single writer limits concurrency. Evidence supports conditional duplicate avoidance, not absolute performance or production claims.

**Next milestone.** Package and documentation gates.

## Phase 9 / Research candidate

2026-12-15 at baf5d0f, plus candidate metadata and line-ending normalization in this checkpoint.

**Objective and research.** Prepare a reproducible handoff against the frozen campaign, annotated sources, implementation decisions and all 25 acceptance items in docs/acceptance.md.

**Implementation and decisions.** Added the CLI suite, example, analysis, trust model, evidence map, report, upstream candidates, CI checks and install metadata. The declared scope is a local Python research candidate. Review found that a missing effect row could hide an admitted operation and that a manual receipt lookup could be directed at another provider. Storage now validates the effect projection and manual reads check the original destination. Tests in test_fault_catalog.py cover both. Raw observations remain pinned to the earlier measured revision.

**Tests, experiments and evidence.** Windows Python 3.12.11 and WSL2 Python 3.12.3 each passed 72 tests. Ruff and mypy passed. Built the source distribution and wheel, installed the wheel alone in a new Windows environment outside the checkout, ran the three-step demo, response loss example, real fault run and replay. Replay matched. README SDK example and internal links checked. Raw verifier reproduced the outcomes. Recomputed BFS output matched stored JSON. uv audit checked 57 packages with no known findings. Every tracked detect-secrets hit was matched to a generated hexadecimal ID or digest in synthetic raw evidence.

**Known failures, assumptions and remaining work.** No container runtime present and local Ollama endpoint unavailable. Limitations in docs/limitations.md remain. No public package publication or third-party actions. A clean wheel check cannot establish production safety.

**Review.** The implementation is local and contract dependent. The strongest evidence comes from independent rows and unsafe controls. Idempotency already solves much of the tested problem. A basic checkpoint is simpler and faster here. The model and simulator are bounded. Neither replaces process testing. Externally visible effects still depend on stable provider behavior. Each optional dependency serves testing, measurement or the comparison. The README describes reproducible commands. No claim of universal delivery, formal proof or independent adoption.

**Next milestone.** Candidate tag and repository verification. Investigate container fault testing, longer-lived comparison workers and delayed remote clients before expanding the guarantee.

## 2026-12-15 follow-up on main

**Objective.** Review the original candidate, reproduce weaknesses, extend external comparisons and improve operator evidence. The research and initial failure probes are in docs/research/recovery-review.md.

**Decisions.** Keep the original candidate tag intact. Test the second workflow engine with local SQLite and automatic startup recovery. Add a surviving HTTP publisher, two-operation checks, generation binding, an operator queue and offline trace verification. No paid services. New work is unreleased.

**Evidence.** The 72-test baseline passed. After changes, 88 tests passed on native Windows and Linux. Ruff and mypy passed. The dependency audit covered 65 packages. A wheel installed independently and ran the demo. The README SDK example ran twice with one resulting publication. The HTML report opened in the local browser and the wrong-content case exposed its worker transition and raw trace. Follow-up experimental revision 0b18bf4 produced eleven matching scenarios and the new 60-trial dataset. Both campaign verifiers passed. See docs/follow-up.md for denominators and limitations.

**Known limits.** Three timed faults missed in the second campaign. Never count them as successful injections. The shared service and model are synthetic. The destination check cannot detect a restored copy with the same generation. A new DBOS comparison tests SQLite only. Public or cloud deployment, Docker, a live model and third-party evaluation remain unverified.

**Next investigation.** A versioned destination with independent restore detection and long-lived workers would test the two largest outstanding assumptions.

## Workflow maintenance

The audit regression suite passed locally (5 tests with `python -m pytest -q tests/test_audit.py`). Ruff passed on src and tests. These checks cover audit behavior and static errors. They leave the recovery campaign and installed wheel to the workflow.

## Reading recovery suite outcomes

Run `agentledger fault suite .local/fresh-run --full` with an unused directory, then `agentledger fault verify-suite .local/fresh-run`. The latest local run matched all 11 expected outcomes, including deliberately unsafe controls. The local test suite passed 88 tests.
