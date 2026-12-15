# Candidate verification index

Read this alongside [phase reviews](../PROJECT_STATUS.md), [known limitations](limitations.md) and the [technical report](report.md). A reference to a test identifies the scope of the check. It does not confer a general guarantee.

| v0.1 criterion | Reproduction or evidence |
|---|---|
| 1. Installable package | pyproject.toml, uv.lock and clean wheel check in phase 9 |
| 2. CPU only | No mandatory runtime dependencies beyond Python and SQLite. Tests on Windows and Linux. |
| 3. Sequential execution | engine.py and the three-step CLI demo |
| 4. Committed results | test_restart.py checks both sides of commit |
| 5. Actual termination | test_window.py, test_restart.py and test_offline.py |
| 6. Explicit contracts | effects.py and dispatch.py |
| 7. Logical operation identity | operation() plus adapter comparison in test_graph.py |
| 8. Stable provider keys | test_provider.py, test_properties.py and test_safety.py |
| 9. Independent effects | Destination.evidence(), failurelab/oracle.py and benchmarks/verify.py |
| 10. Conservative ambiguity | test_effects.py and test_fault_catalog.py |
| 11. Worker ownership | test_workers.py and raw takeovers.jsonl |
| 12. Persistent approval | test_offline.py, test_controls.py and test_boundaries.py |
| 13. Cancellation | architecture.md, test_controls.py and test_fault_catalog.py |
| 14. Deterministic mock | tools.Mock and test_agents.py |
| 15. Agent workload | workloads.report(), coding(), database(), human(), parallel(), long_run() |
| 16. Declarative failures | benchmarks/scenarios/window.json, failurelab/scenarios.py |
| 17. Reproducible traces | test_lab.py replays classification, test_sim.py checks virtual traces |
| 18. Executable invariants | fault oracle, storage validation and dedicated tests below |
| 19. Negative controls | test_window.py, test_safety.py, test_lab.py and models/evidence.json |
| 20. Baselines | memory, two-stage checkpoint, LangGraph and no-lookup Ledger |
| 21. Established integration | LangGraph SQLite adapter, test_graph.py, E6 and follow-up test_dbos.py |
| 22. Measurements | results/raw and generated Markdown under results/processed |
| 23. Research record | research/ and decisions/ |
| 24. Limitations | limitations.md and threat-model.md |
| 25. Report | report.md and methodology.md |

## Safety and liveness checks

I1 and I11 use contiguous checksum validation, forced SQL rollback and projection comparison. I2 and I3 use durable attempt counts, an independent call table, returned values and mutated-result controls. I4 uses stale writes after takeover. I5 compares the operation, key and request digest. I6 counts provider rows. I7 checks unknown outcome decisions, expiration and rejection. I8 checks conflicting votes and a policy switch between attempts. I9 checks both transaction orderings including a send that actually finishes. I10 rejects changed serialization, plan or arguments using Divergence. I12 checks terminal immutability under generated operations. The trace checker is scoped to one publication. Storage and transition tests cover additional cases outside that trace.

Bounded progress is tested by queue contention and expired takeover, live renewal, recovery from a scripted outage, timer eligibility, a separate process granting approval, and the blocked result after a lost response. Scheduling fairness or uptime is assumed.

## Fault catalog

| Requested faults | Exercised path |
|---|---|
| 1–4. Pre-step, durable commit, provider commit, pre-dispatch | after_plan barrier before publication, test_restart.py, test_window.py, test_lab.py |
| 5–7. Response loss and temporary or persistent model outage | test_effects.py, test_agents.py, test_integrations.py |
| 8–12. Duplicate requests or tasks, delayed reply, expired owner, stale completion | test_provider.py, test_workers.py, test_properties.py |
| 13–15. Busy database, rollback, disconnect | test_storage.py, test_effects.py, test_fault_catalog.py. Disconnect closes a real SQLite transaction, without a network database. |
| 16–19. Expiry, changed authorization, cancel, retry limits | test_controls.py, test_safety.py, test_boundaries.py, test_workers.py |
| 20–22. Replay drift, key retirement, invisible receipt | test_properties.py |
| 23–25. Bad response, malformed journal, invalid synthetic file | test_integrations.py, test_restart.py, test_fault_catalog.py |

## Scope choices and open validation

The detailed proposal contains examples and optional directions as well as gates. The implementation uses synchronous Python threads and strict JSON instead of an async orchestration language or a public service. LangGraph is the external system in the timed comparison. A separate follow-up suite covers DBOS and LangGraph. The finite checker is implemented in Python. Synthetic compensation records a correction. No arbitrary inverse operations run. Only scripted branches support parallelism. The harness accepts a single process barrier and one replacement. Multi-fault reduction is limited to simulation. The CLI covers common local workflows using shorter command names. Structured events and CLI counts provide local visibility. Metrics outside the campaign, such as live token cost, continuous peak resource monitoring, independent true time of first defect and statistically powered tail comparisons, remain unmeasured.

Docker was not on PATH. A separately hosted container service and remote network failures were not validated. No live Ollama server responded. The core process tests require neither. See the limitations document for other exclusions.
