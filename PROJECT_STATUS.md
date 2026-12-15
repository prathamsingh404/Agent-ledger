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

