## Phase 0 / Scope

2026-12-15 at a2e5529

**Objective and research.** Investigate overlap and host constraints. See docs/research and ADRs 1–2.

**Implementation and decisions.** Select local SQL transactions, explicit plans and the LangGraph adapter.

**Tests, experiments and evidence.** Inspected Python, SQLite and WSL versions, resolved uv.lock and installed test extras. No correctness runs yet.

**Known failures, assumptions and outstanding scope.** Ubuntu disk missing, Docker unavailable. External API semantics untested.

**Review.** Exact barriers already exist. A separate destination can disprove a journal-only success. Avoid extra services until this works.

**Next milestone.** Restartable sequential plans.

