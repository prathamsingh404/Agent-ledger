# AgentLedger

AgentLedger is a local Python runtime and fault-testing toolkit for long-running AI workflows. It records model outputs, tool results, approvals and external operations in SQLite. Its test harness can stop a worker at a named boundary, launch a replacement and count what actually changed at the destination.

**Status** · Research candidate `v0.1.0-rc.1` · Python 3.12 tested · CPU only · No API key required

[Quick start](#quick-start) · [Run a crash test](#kill-a-worker-after-publication) · [Python SDK](#python-sdk) · [Measurements](#what-the-pilot-found) · [Technical report](docs/report.md) · [Acceptance evidence](docs/acceptance.md)

## Why this exists

A report-writing agent calls a publishing tool. The publisher commits the report. The worker dies before it can record the response.

The next worker sees an unfinished step. It cannot tell from that fact alone whether the report exists. An ordinary retry could publish a second copy. A checkpoint of the research plan saves computation but cannot settle the publication question.

AgentLedger separates three responsibilities.

| Component | Responsibility | Can I use it separately? |
|---|---|---|
| [Runtime](src/agentledger/engine.py) | Execute named steps, retain results, coordinate workers and suspend for a timer or approval | Use the Python API or CLI |
| [EffectGuard](src/agentledger/effects.py) | Decide whether to send, reuse a key, look up a receipt or block | Import the policy without opening a database |
| [FailureLab](src/agentledger/failurelab) | Inject a process failure, inspect provider evidence and check recovery | Run the LangGraph or control applications without starting the Ledger runtime |

The key distinction is between **a request and an effect**. Two creation requests can be safe if the destination recognizes the same operation and returns its original receipt. One local success message can also conceal two physical publications.

## Quick start

Use a local directory on a machine with Git, Python 3.12 and [uv](https://docs.astral.sh/uv/). The commands below run from the checkout on Windows PowerShell or Linux. The locked setup installs test tools, the optional LangGraph adapter and measurement dependencies.

~~~sh
git clone https://github.com/prathamsingh404/Agent-ledger.git
cd Agent-ledger
uv sync --locked --all-extras
uv run --no-sync agentledger doctor
uv run --no-sync agentledger demo first
uv run --no-sync agentledger validate first
~~~

The demo commits three steps. The last returns `[1, 2]`. Run the same demo ID again and inspect the event list. There should still be only one completion per step. The doctor command initializes the selected file and prints the Python and SQLite versions, database settings, optional packages and detected executables. CLI availability does not establish service health.

For just the core in an active virtual environment, use `python -m pip install .` and invoke `agentledger` directly. The core uses the Python standard library. A Python build with SQLite and JSON support is required. The repository is the installation source.

### See a lost response in seconds

~~~sh
uv run --no-sync python examples/recovery.py
~~~

This example commits a publication, deliberately loses the reply, reopens the workflow and asks the destination for a receipt. The two databases are in a fresh temporary directory. Expected output is shown below.

~~~text
After losing the response queued
After reopening completed
Creation requests 1
Publications 1
~~~

This is a response-loss test. The next example actually terminates a process.

## Kill a worker after publication

~~~sh
uv run --no-sync agentledger fault run benchmarks/scenarios/window.json --output window-trace.json
uv run --no-sync agentledger fault replay window-trace.json --output replay-trace.json
~~~

Use new output names for each run. The CLI refuses to overwrite evidence. The parent waits until the independent publication transaction has committed, kills the child before the result reaches the workflow, and starts one fresh worker. Every trial uses its own temporary databases. The scenario cannot point at your application's database.

Look for the following fields in the printed JSON or the saved trace.

| Field | Expected in the supplied scenario |
|---|---|
| `fired` and `exitcode` | True and a nonzero exit code. The platform determines the code. |
| `at_kill.effects` | One row before the replacement starts |
| `evidence.requests` | Two distinct attempt IDs with the same operation, fingerprint and provider key |
| `evidence.effects` | One physical publication |
| `events` | A durable intent, dispatch, takeover, recovery decision and step completion |
| `result` and `violations` | PASS and an empty list |
| `same_class` on replay | True when the outcome class and violated invariant names match |

To print a compact summary on either platform, run the following from the folder containing the trace.

~~~sh
python -c "import json; t=json.load(open('window-trace.json')); print(t['result'], t['fired'], len(t['evidence']['requests']), len(t['evidence']['effects']))"
~~~

### Challenge the checker

Copy [window.json](benchmarks/scenarios/window.json), keep the barrier fixed and change the framework and contract. Use the same fault command with the new file. These are expected behaviors, with actual measured outcomes below.

| Framework | Contract | Recovery |
|---|---|---|
| ledger | idempotent | Send again under the same key |
| ledger | reconcile | Read the existing receipt |
| ledger | unknown | Persist a block for operator review |
| checkpoint | blind | Deliberately duplicate the publication and trigger I6 |
| graph | idempotent | Restart a persistent LangGraph thread and re-enter the incomplete publication node |
| memory | idempotent | Repeat research, then rely on the destination key |

An unsafe counterexample intentionally returns exit code 1. Missing capabilities are reported separately. A missed fault cannot pass. Exit code 2 indicates invalid input or a command error. A safe block is a valid test observation and an unfinished workflow.

~~~sh
uv run --no-sync agentledger fault capabilities
uv run --no-sync agentledger fault simulate --mode idempotent --seed 42
uv run --no-sync agentledger fault minimize --mode blind --faults delay,loss,expire
~~~

The last two commands use a small virtual-time model. Minimization preserves the duplicate-effect class in that model. Real process replay cannot recreate the exact operating-system schedule. See the [barrier catalog and trace guide](docs/failurelab.md).

## How the runtime fits together

~~~mermaid
flowchart LR
    U[Python or CLI] --> W[Worker]
    W --> J[(Workflow SQLite)]
    W --> G[EffectGuard]
    G --> W
    W --> P[Provider adapter]
    P --> D[(Destination SQLite)]
    L[FailureLab parent] -->|start and kill| W
    L -->|read actual rows| D
    L -->|check transitions| J
    L --> A[External application adapter]
    A --> P
~~~

The scheduler and journal share one local database. A worker acquires a due run in a short write transaction. It receives a new epoch and periodically extends its lease. A replacement can reclaim an expired run. Every normal worker transition checks ownership. A late result from the old worker cannot overwrite the new owner's state.

Operations have explicit names. Resuming loads prior outputs, checks their fingerprints and continues at unfinished work. The runtime never reruns arbitrary Python orchestration to reconstruct control flow. The plan is immutable within a run ID. New behavior needs a new versioned definition and a deliberately chosen execution identity. Creating a new run for an uncertain publication can create another effect.

The CLI uses `ledger.db` and `ledger.db.provider.db` by default. Place `--db path/to/run.db` before the command to select a different local file. Trusted operators can inspect results. Keep both files private.

## Python SDK

~~~python
from agentledger.engine import Engine, plan, step
from agentledger.provider import Destination

destination = Destination("reports.db")
engine = Engine("workflows.db", provider=destination)
workflow = plan(
    step("title", "value", "Weekly sample summary"),
    step(
        "publish",
        "publish",
        {"title": {"$": "title"}},
        contract={"mode": "idempotent", "ttl": 3600},
        attempts=3,
        base=0.25,
        jitter=0.2,
    ),
)
engine.submit("weekly-001", workflow)
engine.run("weekly-001")
print(engine.inspect("weekly-001"))
print(destination.evidence()["effects"])
~~~

Run the example in a new directory. A reference of the form `{"$":"title"}` resolves to an earlier result. Use stable names for repeated steps. For example, materialize `chapter.0` and `chapter.1` when building a plan. A plan with duplicate names or a forward reference is invalid. The destination above is synthetic and never posts to an outside service.

`run` makes one acquisition and executes until a terminal state, wait, retry or block. It returns None when no matching work is eligible. Run again when due or start a polling worker. Inspect the current state with `inspect` and the verified journal with `engine.db.validate(run_id)`.

### Try a complete report workflow

~~~sh
uv run --no-sync agentledger submit study report
uv run --no-sync agentledger run study
uv run --no-sync agentledger approvals study
~~~

The first worker calls a scripted model, retrieves synthetic documents, extracts a fact, drafts the report and verifies the fact. It then persists the proposed publication and stops. Read the action, policy and expiry. To authorize that specific action, replace `FINGERPRINT` with its displayed `fp` value.

~~~sh
uv run --no-sync agentledger vote study publish FINGERPRINT approve --actor reviewer
uv run --no-sync agentledger run study
uv run --no-sync agentledger status study
uv run --no-sync agentledger effects study
uv run --no-sync agentledger metrics study
~~~

Use `deny` to reject. A matching repeated vote returns the original outcome. A conflicting vote fails. The actor name is local attribution. There is no login service. The recorded policy and exact resolved request must still match at dispatch.

### Workloads and tools

| CLI example | What it exercises |
|---|---|
| demo | Three sequential committed results |
| report | Two scripted model calls, three read or validation tools, approval and publication |
| coding | A predefined arithmetic correction inside a temporary fixture, a fixed check and publication |
| database | Synthetic balance, deterministic update, atomic local record and reconcilable external publication |
| human | Durable approval attached to a proposed publication |
| parallel | Three scripted branches, one temporary failure and a stable ordered join |
| long | Ten mixed steps by default. Use `workloads.long_run(50)` or up to 500 via Python. |

The [workload definitions](src/agentledger/workloads.py) are runnable examples. Mock responses, tool suggestions, delays, rate limits, malformed responses, outages and lost replies are scripted. A returned tool suggestion is data. It cannot execute commands or change recovery policy. The optional `tools.Ollama` adapter uses the local loopback chat API. Its live behavior was not measured.

### Operate a worker

| Command after `agentledger` | Behavior |
|---|---|
| `init` or `doctor` | Initialize storage and inspect settings |
| `worker --concurrency 2` | Poll eligible runs. Ctrl+C stops further polling and waits for active work. |
| `submit ID EXAMPLE` | Persist a plan without executing it |
| `run ID` | Execute or recover eligible work |
| `status ID`, `validate ID`, `metrics ID` | Inspect results, check the ordered journal or count events by type |
| `cancel ID` | Cancel future admissions, including pending timers, approvals and retries |
| `effects ID` | Inspect outcome, operation ID, fingerprint and receipt |
| `reconcile ID STEP` | Ask the same destination for a matching receipt. A confirmed blocked run may resume. A cancelled run stays cancelled. |
| `backup snapshot.db` | Make an online backup of the workflow database to a fresh filename |

Use `--compact` before a command for single-line JSON. For recovery from a backup, stop workers and use a separate restored file with the original destination via the SDK. Validate history and reconcile outstanding external work before allowing dispatch. Never copy a live database by hand or assume a workflow backup restores provider state.

## What the pilot found

Measured on a Ryzen 7 260 laptop under WSL2, Python 3.12.3 and SQLite 3.45.1. No GPU or live model. Four warmups were set aside. The measured campaign used 60 process trials in four shuffled blocks. Each row below covers **four trials at the same provider commit barrier**. Counts are totals across those trials.

| Application | Policy | Creation requests | Published rows | Completed safely |
|---|---|---:|---:|---:|
| AgentLedger | Stable key | 8 | 4 | 4/4 |
| AgentLedger | Read receipt | 4 | 4 | 4/4 |
| AgentLedger | Unknown outcome | 4 | 4 | 0/4, all blocked |
| LangGraph | Stable key | 8 | 4 | 4/4 |
| Basic checkpoint | Stable key | 8 | 4 | 4/4 |
| Memory loop | Stable key | 8 | 4 | 4/4 |
| Basic checkpoint | Blind retry | 8 | 8 | 0/4 |
| LangGraph | Blind retry | 8 | 8 | 0/4 |
| Memory loop | Blind retry | 8 | 8 | 0/4 |

**The provider contract explains most of the difference in physical results.** Even the memory loop avoided duplicate publications with a stable key. It did repeat the model work, making eight model calls where each persistent application made four. The blind applications deliberately omitted protection. These results do not identify a framework bug.

Across all measured trials, 40 passed, 14 exposed the intended duplicate in unsafe applications, four blocked safely and two random attempts missed their fault. The 14 observations represent one failure class. All four expired owners were prevented from overwriting the replacement result in separate takeover tests.

**There was a cost.** Median recovery at the keyed window was 453.4 ms for AgentLedger and 169.7 ms for the basic checkpoint. The 450 ms Ledger lease, subprocess startup and distinct checkpoint strategies affect these numbers. Across 96 ten-step workflows, median throughput changed from 5.14 to 5.27 jobs/s as concurrency went from one to four. Step p95 rose from 25.85 to 178.99 ms. This small local sample provides little evidence of improved throughput.

[Technical report](docs/report.md) · [Experimental design](docs/methodology.md) · [Full comparison](results/processed/pilot.md) · [Additional metrics](results/processed/diagnostics.md) · [Raw manifest and trials](results/raw/a6b61a9621b94b509376d9bacb09069b)

### Verify or repeat the measurements

~~~sh
uv run --no-sync python benchmarks/verify.py results/raw/a6b61a9621b94b509376d9bacb09069b
uv run --no-sync agentledger benchmark report results/raw/a6b61a9621b94b509376d9bacb09069b
uv run --no-sync python benchmarks/metrics.py results/raw/a6b61a9621b94b509376d9bacb09069b
uv run --no-sync agentledger benchmark run results/raw
~~~

The final command starts a new campaign and prints its unique folder. Run it from a clean checkout with all extras installed. The verifier checks the published design, lock hash, clean revision, matched publication identity, counts and expected decisive outcomes. It deliberately fails on a changed experiment. Block zero is warmup. The report explains the measured revision and later validation changes. Expect different wall times and random fault activation on another machine.

## Correctness boundaries

* A committed result is reused when the same plan resumes. Unfinished model calls may be billed again. Do not equate successful completion with zero lost work.
* A local transactional record shares the completion transaction. An external operation has a separate commit. Prepared intent, admitted dispatch and verified receipt are different states.
* A key is safe only under the declared provider contract and retention horizon. Absence in an eventually consistent query cannot prove that the original action failed.
* A cancelled run stops admitting new work. A request already admitted may still reach the provider. Inspect its state and reconcile it. A compensating action is a new operation with its own history.
* The journal checks accidental inconsistencies. A privileged writer can rewrite both values and hashes. No authentication, hostile-code sandbox, distributed database, power-loss proof or universal exactly-once guarantee is provided.
* Linux is the primary process-test platform. The suite also ran on native Windows. Use a Linux filesystem inside WSL2 for active databases. The optional [Compose fixture](compose.yaml) was not run because Docker was unavailable. The HTTP paths were tested over real loopback sockets.

Read the [architecture](docs/architecture.md), [guarantees](docs/guarantees.md), [threat model](docs/threat-model.md), [limitations](docs/limitations.md) and [phase log](PROJECT_STATUS.md) before adapting this to other infrastructure.

## Tests and development

~~~sh
uv run --no-sync python -m pytest -q
uv run --no-sync ruff check src tests benchmarks models examples
uv run --no-sync mypy src
uv run --no-sync python models/explore.py
uv audit --locked
uv build
~~~

The finite search includes deliberately unsafe variants. Its [saved output](models/evidence.json) contains counterexamples for stale commits, duplicate application, ambiguous retries and changed authorization. It explores a small abstract model. It cannot establish correctness of arbitrary Python executions.

### Prior work and contributing

Restate, Temporal, DBOS, Inngest, Trigger.dev and LangGraph already provide important durable execution mechanisms. Agent Durability Lab already demonstrates exact fault barriers and unsafe controls. See the [literature review](docs/research/literature-review.md), [ecosystem comparison](docs/research/ecosystem-comparison.md) and [candidate contributions](docs/research/upstream-opportunities.md).

For a bug report include the commit, operating system, Python and SQLite versions, smallest synthetic scenario, expected contract, observed result and sanitized trace. Avoid attaching real prompts, credentials or databases. For changes, add a regression that fails before the fix, keep the unsafe control, document unsupported cases and run the commands above. See [AGENTS.md](AGENTS.md) for repository maintenance guidance.

### License and citation

Released as source under the [MIT License](LICENSE). Use [CITATION.cff](CITATION.cff) to cite the software. Cite the exact Git commit and experiment ID when referring to benchmark data.
