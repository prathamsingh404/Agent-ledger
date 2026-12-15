# AgentLedger: Contract-aware recovery at the publication boundary

> This report describes the original pilot. See the [follow-up review](follow-up.md) for a fresh campaign, DBOS tests and content checks on main.

Technical report for 0.1.0rc1, December 15, 2026. Local engineering study, without peer review.

## Abstract

We killed Python workers after a synthetic provider had durably created a publication and before the client could record the response. On four trials per strategy, persistent checkpoints and an unkeyed retry produced eight publications for four intended operations. With provider deduplication, all four execution strategies produced four publications for the same eight requests per strategy. Ledger's lookup policy used four creation requests and four successful lookups. With neither facility it left all four runs unresolved. These observations characterize the tested application contracts. They do not establish that any particular orchestration engine is necessary or sufficient for effect safety.

## Motivation and related work

A workflow can know what it planned to do and still lack evidence of what happened elsewhere. Retrying a publication can turn a recoverable process failure into duplicate public state. A terminal success counter misses this failure.

Workflow replay, transactional steps and checkpoints have extensive precedent. Agent Durability Lab already pairs exact failures with unsafe and protected applications. Permission to Retry distinguishes authority and outcome evidence. Promptly Crashed analyzes storage behavior below our application boundary. FoundationDB and lineage-driven fault injection motivate controlled inputs and purposeful placement. Our engineering contribution is a reusable Python fixture, a small explicit policy and an inspectable cross-framework application comparison. See the [annotated literature](research/literature-review.md), [framework comparison](research/ecosystem-comparison.md) and [bibliography](research/references.bib). We make no priority claim.

## Implementation and model

One local SQLite database owns workflow state, another owns provider requests and physical rows. The provider checks the key and fingerprint in the insertion transaction. In the experiment both clients and provider code run in the worker process. The parent's independent connection survives and reads committed rows after termination and after recovery. The fixture models a durable destination, without a separate network server in this campaign. HTTP socket tests are a separate integration result.

A durable admission precedes dispatch. A matching receipt, an authorized same-key retry or a read-only lookup may allow progress. A negative observation without proof is insufficient. A run without a sound recovery path blocks. A local operation instead shares its database transaction with completion. See [state transitions](architecture.md) and [failure assumptions](guarantees.md).

### Questions

* RQ1 asks whether the publication count survives a crash under each contract.
* RQ2 asks what completion and request costs follow from conservative handling.
* RQ4 asks whether a common oracle works at a matched application boundary in another framework.

The [frozen design](../benchmarks/design.json) and [methodology](methodology.md) precede the run. E2, E3 and E5 are secondary diagnostics.

## Setup and measurement

Run [a6b61a9621b94b509376d9bacb09069b](../results/raw/a6b61a9621b94b509376d9bacb09069b/manifest.json) used clean commit `17bd2d0` under Ubuntu 24.04 on WSL2 Linux 6.6.87.2, Ryzen 7 260 host, 16 visible logical CPUs, about 11.25 GiB guest RAM, Python 3.12.3 and SQLite 3.45.1. Work and databases ran on guest storage. CPU only. LangGraph 1.3.3 used langgraph-checkpoint-sqlite 3.2.0 with synchronous durability and a stable thread. The Python application performs scripted planning, synthetic retrieval, extraction, and publication. Every arm uses matching action content. Grouping of preparation differs. Memory discards all local results, checkpoint saves each of two stages, LangGraph uses two nodes, and Ledger saves the four named operations separately.

A parent observes a pipe message at the chosen point. At precise barriers the worker waits before continuing. The parent kills, joins, reads provider state and launches one replacement. Process tests use SIGKILL on Linux. The time-based control starts its timer at readiness. Fresh databases and processes isolate trials. The first clean trial for each framework is excluded as warmup. Four blocks shuffle arm order. Times include import and startup costs. Observations within each host and workload may be correlated.

## Findings

The [full table](../results/processed/pilot.md) lists medians, ranges and every outcome. [Diagnostics](../results/processed/diagnostics.md) include step intervals, transactions and storage. Of 60 measured trials, 42 actually killed a process. Of these, 38 ended completed, but only 24 both completed and passed the safety check. The remaining 14 completions duplicated a publication under deliberately unsafe policy. Four blocked. Sixteen clean runs passed. Two random attempts did not fire.

| Experiment | Observation | Interpretation |
|---|---|---|
| E1. Provider commit | Four keyed runs per framework generated eight creation requests and four effects each. The three blind controls each generated eight effects. | Receiver deduplication was sufficient even for the memory loop on this one effect. Persisting preparation alone did not protect an unfinished unkeyed operation. |
| E2. Takeover | Four attempts by epoch one after epoch two finished were rejected. The winner's value remained intact. | Local SQL fencing worked on these schedules. The external service does not consult this epoch. |
| E3. Reuse | At the keyed commit barrier the memory arm invoked the model eight times. Each persistent arm invoked it four times. In four additional Ledger kills after preparation the model ran four times. | The four eligible committed responses were reused. No live model, billing data or token savings were measured. |
| E4. Contract change | Lookup completed 4/4 with four creations. Removing lookup and declaring uncertainty completed 0/4 with the same four creations. Keys completed 4/4 via eight creations requested. | The conservative no-lookup arm avoided a duplicate at the cost of four unresolved jobs. The provider records creation requests separately from reads. |
| E5. Placement | Exact checkpoint control detected the duplicate in 4/4 attempts. Random timing detected it in 2/4. Two random faults missed. | Both activated random failures also detected the issue. This tiny, delay-sensitive pilot cannot quantify a general efficiency advantage. |
| E6. Shared barrier | Ledger and LangGraph used the same keyed identity, fingerprint and independent oracle. Both passed 4/4. LangGraph with a deliberately blind application duplicated in 4/4. | This is application misuse as a negative control. It does not demonstrate a framework defect. |

### Performance and negative findings

At the keyed window, median total milliseconds were 354.5 for checkpoint, 369.1 for memory, 713.8 for Ledger and 2997.4 for LangGraph. Median recovery was 169.7, 191.8, 453.4 and 1619.6 ms respectively. The basic checkpoint application was faster than Ledger in this test. Ledger pays for a 450 ms lease and more transactions. These measurements cannot isolate each cause. Graph import, setup, saver configuration and cold launch are included. They cannot predict steady-state framework performance.

Twelve batches of eight ten-step workflows completed 96 jobs. Median throughput was 5.14, 5.19 and 5.27 jobs/s at one, two and four worker threads. The pooled step p95 grew from 25.85 to 178.99 ms. A single writer and lock contention are plausible causes. No causal profiling was performed. Extra workers did little for aggregate throughput and worsened tail latency here. The batch harness measures direct claim and execute calls without the worker daemon's heartbeat overhead.

### Additional checks and threats to validity

The [bounded model](../models/explore.py) explores two workers, one intent, one possible takeover, one change of authorization, delayed application, response loss and completion. Breadth-first search explores 84 distinct keyed and 60 unkeyed states with no enumerated counterexample under the stated transitions. Disabling fencing, provider deduplication, uncertain-outcome protection or approval checks produces [counterexamples](../models/evidence.json). The keyed environment assumes permanent deduplication. Expiration is tested separately in Python. This finite abstraction does not prove the implementation correct.

The runtime and the fixture share serialization and supplied identity functions. An identity error shared by both could escape comparison. Physical rows remain independent of journal success. Repeated unsafe observations exercise a single failure class. Each performance cell has four samples, so we omit confidence and significance claims and p99 comparisons. There are no results for arbitrary networking, database loss, actual LLM reliability or production providers. See [limitations](limitations.md). Future work should vary the time between admission and arrival across actual key expiration, introduce a separately administered provider and compare equivalent long-lived workers.

## Reproduction and appendix

Use the README installation and verification commands. For the measured implementation check out the recorded revision in a separate clean clone and run `uv sync --locked --all-extras`, then `uv run --no-sync python -m agentledger.campaign run results/raw`. Release code adds projection and destination checks after measurement. The original rows are retained at [trials](../results/raw/a6b61a9621b94b509376d9bacb09069b/trials.jsonl), [batches](../results/raw/a6b61a9621b94b509376d9bacb09069b/batches.jsonl) and [takeovers](../results/raw/a6b61a9621b94b509376d9bacb09069b/takeovers.jsonl). Use the release verifier against the stored folder. Regenerate both tables with the commands in the README. No timing values are test expectations.
