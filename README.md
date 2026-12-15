# AgentLedger

**Kill an AI worker after it publishes a report. Restart it. Check what the publisher actually saved.**

AgentLedger is a Python toolkit for testing how AI workflows recover from crashes. It also includes a small runtime that saves completed work in SQLite. You can use the crash tests with AgentLedger, LangGraph or DBOS.

[Run the demo](#run-the-demo) · [Read a real failure](#the-test-that-counting-would-miss) · [See the numbers](#what-we-measured) · [Use Python](#use-the-python-api) · [Review the evidence](#how-to-check-the-research)

![Windows and Linux checks](https://github.com/prathamsingh404/Agent-ledger/actions/workflows/check.yml/badge.svg)

## The problem in one minute

Imagine a research assistant that reads 30 documents, writes a summary and publishes it to a team page. This is the part that goes wrong.

1. The assistant sends the finished report to the publisher.
2. The publisher saves it.
3. The assistant's process dies **before it saves the reply**.
4. Another worker opens the job. It sees an unfinished publication step.

Should it publish again?

If the first request never arrived, a retry might be exactly right. If the first request succeeded, a retry could leave two copies. Both situations can look identical to the worker.

AgentLedger lets you test that moment. It saves the worker's history in one database and the publisher's records in another. After a crash, a separate process looks at both.

| What the worker knows | What it can do | What to look for |
|---|---|---|
| The publisher remembers a stable request key | Send the same request again with that key | Two requests, one publication |
| The publisher can find a previous receipt | Ask for the receipt before sending anything else | One creation request, one publication |
| The worker has neither guarantee | Pause the job for review | A visible unfinished job |
| A deliberately unsafe worker simply tries again | Observe what goes wrong | Two requests, two publications |

Everything in the demo stays on your machine. The requests, database writes, worker processes and process kills are real. The research documents, model responses and publishing business are synthetic. You need no GPU, cloud account or paid model key.

## Run the demo

### 1. Install

Use Git, Python 3.12 and [uv](https://docs.astral.sh/uv/). These commands work in Windows PowerShell and Linux shells. If you already have the repository, start in its root directory and skip the first two commands.

~~~sh
git clone https://github.com/prathamsingh404/Agent-ledger.git
cd Agent-ledger
uv sync --locked --all-extras
uv run --no-sync agentledger doctor
~~~

The first install downloads the locked dependencies. The doctor command prints your Python version, database settings and available integrations. It also creates the default workflow database. A working local database reports `journal_mode` as `delete`, `synchronous` as `2` and `foreign_keys` as `1`.

If you only need the core runtime, install the checkout in a virtual environment with `python -m pip install .`. You can then use `agentledger` directly. The core uses the Python standard library. The full comparison adds LangGraph and DBOS. The benchmark runner also uses psutil.

### 2. Run the crash suite

~~~sh
uv run --no-sync agentledger fault suite .local/my-first-run --full
~~~

Open **`.local/my-first-run/index.html`** in your browser. On Windows you can open it from PowerShell with `Start-Process .local/my-first-run/index.html`. It works offline. Click any row to see what the first worker did, where it died, and what the replacement did next. Every row links to its raw JSON evidence.

The suite writes into a new folder. Choose a new name on each run to preserve previous results. Without `--full` it runs seven built-in cases. With `--full` it adds two LangGraph cases and two DBOS cases.

**How can the suite pass when some rows are red?** Five cases deliberately use broken applications. We want the checker to catch the mistakes. The suite fails if an unsafe control slips through, a required worker kill never happens, a framework is unavailable, or the recorded evidence disagrees with the prediction.

### 3. Inspect a single crash

~~~sh
uv run --no-sync agentledger fault run benchmarks/scenarios/http.json --output http-trace.json
uv run --no-sync agentledger fault audit http-trace.json
uv run --no-sync agentledger fault replay http-trace.json --output replay-trace.json
~~~

These three commands answer different questions.

* **Run** starts a local HTTP publisher and a separate worker. The publisher saves the report and pauses before sending the reply. The parent kills the worker. The publisher stays alive. A fresh worker asks it for a receipt.
* **Audit** checks the saved file without running the workflow again. It compares the recorded writes, contents, receipts, worker events and reported outcome.
* **Replay** starts a fresh experiment with the same settings. It reports whether the outcome and the list of broken rules match. Process IDs and elapsed times can change.

You should see a confirmed kill, one creation request, one saved publication, one receipt and a passing result. To run the same kind of failure with a key instead of a receipt lookup, use [window.json](benchmarks/scenarios/window.json).

### 4. Check the results that came with the repository

~~~sh
uv run --no-sync agentledger fault verify-suite results/recovery-suite
uv run --no-sync agentledger fault audit results/recovery-suite/case-02.json
~~~

This reads the committed data. It does not start another worker. The [saved report](results/recovery-suite/index.html) opens as a normal web page in your local clone. GitHub displays the HTML source, so the table below also links directly to each trace.

## The test that counting would miss

The agent has two jobs. Publish the finding `17 samples`, then save the message `Archive complete`. A worker dies after the first write. The replacement finishes the work but a deliberately faulty tool saves the wrong text for the second message.

| Check | Expected | Observed in the unsafe case |
|---|---|---|
| Final workflow status | Completed | Completed |
| Stored rows | 2 | 2 |
| Receipts | 2 | 2 |
| Contents of the second row | Archive complete | Different text |

A check that only counts rows would pass. FailureLab reads the actual stored text, calculates a short digital fingerprint of it and compares it with the expected content. The result is **`WRONG_BODY`**. The trace stores the fingerprint so readers can compare results without including full publication bodies.

~~~sh
uv run --no-sync agentledger fault audit results/recovery-suite/case-06.json
~~~

This command intentionally exits with code 1. The saved trace is consistent and the application made a mistake. The suite treats catching that specific mistake as a successful test.

To reproduce the unsafe experiment and then compare it with the protected two-write case, run each command separately.

~~~sh
uv run --no-sync agentledger fault run benchmarks/scenarios/wrong.json --output wrong-trace.json
uv run --no-sync agentledger fault run benchmarks/scenarios/pair.json --output protected-trace.json
~~~

The two scenarios test different boundaries. The wrong-content case kills the worker at the first publication. The protected case kills it at the second. When the second write is interrupted, the first result should survive and only the second request should repeat.

## What we measured

### Eleven checks with real worker termination

The following is one saved run of each case. Each entry links to the actual trace. A **request** means a request to create a record. A **write** means a new row the publisher committed. Asking for an existing receipt is a read.

| Case | Requests | Writes | What happened |
|---|---:|---:|---|
| [01 · AgentLedger with a key](results/recovery-suite/case-01.json) | 2 | 1 | The publisher recognized the retry |
| [02 · HTTP receipt lookup](results/recovery-suite/case-02.json) | 1 | 1 | The replacement found the receipt |
| [03 · No safe retry](results/recovery-suite/case-03.json) | 1 | 1 | The worker stopped and asked for review |
| [04 · Crash on the second write](results/recovery-suite/case-04.json) | 3 | 2 | The first result survived and the second request repeated safely |
| [05 · Blind checkpoint retry](results/recovery-suite/case-05.json) | 2 | 2 | Duplicate detected |
| [06 · Right count, wrong content](results/recovery-suite/case-06.json) | 3 | 2 | Wrong text detected |
| [07 · Receipt without a write](results/recovery-suite/case-07.json) | 2 | 1 | A claimed second success had no matching row |
| [08 · LangGraph with a key](results/recovery-suite/case-08.json) | 2 | 1 | The thread resumed with its saved research |
| [09 · LangGraph blind retry](results/recovery-suite/case-09.json) | 2 | 2 | Duplicate detected |
| [10 · DBOS with a key](results/recovery-suite/case-10.json) | 2 | 1 | The pending workflow recovered |
| [11 · DBOS blind retry](results/recovery-suite/case-11.json) | 2 | 2 | Duplicate detected |

All 11 cases matched the expected behavior. Five completed safely, five deliberately unsafe applications were caught and one job stayed blocked. These cases test application choices. They provide no evidence of a LangGraph or DBOS defect.

### A separate 60-trial experiment

The larger experiment asks how often different strategies recover under the same conditions. It ran on a Ryzen 7 260 laptop with Ubuntu under WSL2, Python 3.12.3 and SQLite 3.45.1. There were four warmups followed by four shuffled blocks of 15 trials. DBOS and the two-write controls belong to the separate suite above.

| Outcome | [Original run](results/processed/pilot.md) | [Follow-up run](results/processed/review.md) |
|---|---:|---:|
| Passed | 40 | 40 |
| Deliberately unsafe application duplicated a write | 14 | 13 |
| Safely blocked | 4 | 4 |
| Random crash attempt missed its target | 2 | 3 |
| Total measured trials | 60 | 60 |

The difference came from the random crash attempts. In the follow-up, all four exact crashes in the blind checkpoint test exposed a duplicate. Only one of the four random attempts fired. That one also exposed a duplicate. The sample is too small to claim a general improvement.

**The simplest strategy did surprisingly well.** Even the memory-only application avoided duplicate publications with a stable key. It did the model work twice, making eight model calls across four crashes. The persistent applications made four. Saving progress and protecting external writes solve different problems.

**There was a speed cost.** In the follow-up, median recovery after a keyed publication took 449.7 ms with AgentLedger and 165.2 ms with the basic checkpoint. AgentLedger used a 450 ms worker lease. Process startup, imports and different database work are included. These are cold local runs.

All 96 ten-step jobs completed. Going from one to four workers moved median throughput from 6.10 to 6.33 jobs per second. The time below which 95% of steps finished rose from 22.19 to 116.42 ms. This is a reason to measure SQLite contention before increasing worker counts. All four late attempts to overwrite a replacement worker's result were rejected.

[Follow-up timings](results/processed/review.md) · [Step and storage measurements](results/processed/review-diagnostics.md) · [Raw follow-up data](results/raw/29d428f70bdf46568bb9f2bff8570f7e) · [Original technical report](docs/report.md)

## How the three parts work together

~~~mermaid
flowchart LR
    A[Python app or CLI] --> W[Worker]
    W <-->|Save and reuse results| J[(Workflow database)]
    W <-->|Ask what is safe| G[EffectGuard]
    W --> P[Publisher]
    P --> D[(Publisher database)]
    L[FailureLab] -->|Stop and replace| W
    L -->|Check saved rows| D
    L -->|Check history| J
    L --> X[LangGraph or DBOS]
    X --> P
~~~

| Part | Plain-language job | Start reading here |
|---|---|---|
| Runtime | Remember what the worker finished | [engine.py](src/agentledger/engine.py) |
| EffectGuard | Decide what can safely happen next | [effects.py](src/agentledger/effects.py) and [dispatch.py](src/agentledger/dispatch.py) |
| FailureLab | Cause a specific failure, then check the outcome | [process.py](src/agentledger/failurelab/process.py) and [audit.py](src/agentledger/failurelab/audit.py) |

You can run the comparison applications without using the AgentLedger runtime. The [LangGraph adapter](src/agentledger/failurelab/graph.py) uses a persistent thread, a SQLite saver and synchronous checkpoints. The [DBOS adapter](src/agentledger/failurelab/dbos_adapter.py) uses two persisted steps and a fixed workflow ID. The replacement starts DBOS and retrieves that existing workflow. The suite checks that the DBOS replacement actually resumed and that the scripted model ran once.

## Use the Python API

Create a file called `weekly.py` in the project root and run it with `uv run --no-sync python weekly.py`.

~~~python
from agentledger.engine import Engine, plan, step
from agentledger.provider import Destination

publisher = Destination("reports.db")
worker = Engine("workflows.db", provider=publisher)

weekly = plan(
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

worker.submit("weekly-001", weekly)
worker.run("weekly-001")
print(worker.inspect("weekly-001"))
print(publisher.evidence()["effects"])
~~~

Run the file twice from the same directory. The second run should show the saved result and the same publication. Open the workflow and publisher databases separately to see how the two sides recorded the action.

| Line or setting | What it means |
|---|---|
| `weekly-001` | The name of this specific job. Reuse it when recovering that job. |
| `title` | A unique name for one step in the job |
| `{"$": "title"}` | Use the earlier result called title |
| `idempotent` | The publisher recognizes repeated requests with one stable key |
| `ttl=3600` in the contract | The provider remembers the key for a limited time. This example uses one hour. |
| `attempts=3` | Allow up to three admitted attempts, including an interrupted attempt |
| `base=0.25` | Start retry delays at a quarter of a second before applying jitter |
| `jitter=0.2` | Reduce the chosen delay by a random fraction of up to 20% |

Use a fresh ID for a genuinely new job. If you change the plan but reuse an existing ID, the runtime raises `Divergence`. Giving an uncertain job a brand-new ID can accidentally authorize another publication. Investigate the original one first.

The worker runs until it finishes, stops for review, or has to wait. When nothing is due, `run` returns `None`. A polling worker can pick up the job later. Each run has a fixed sequence of named steps. Build loop names such as `chapter.0` and `chapter.1` before submitting the plan.

## Walk through a human approval

Suppose an assistant can draft a report by itself but needs a person to approve the final publication. Use this built-in example to separate those two parts.

~~~sh
uv run --no-sync agentledger submit study report
uv run --no-sync agentledger run study
uv run --no-sync agentledger inbox
uv run --no-sync agentledger approvals study
~~~

The first worker plans the research, fetches two sample documents, extracts a fact, writes a draft and checks that fact. It saves a request for approval and stops. You can close your terminal now. The request is in SQLite.

The inbox shows the job ID, step, state and fingerprint. Use `approvals study` to inspect the exact proposed action. Copy the `fp` value and replace `FINGERPRINT` below. The command intentionally requires the value that identifies the action you reviewed.

~~~sh
uv run --no-sync agentledger vote study publish FINGERPRINT approve --actor reviewer
uv run --no-sync agentledger run study
uv run --no-sync agentledger status study
uv run --no-sync agentledger effects study
uv run --no-sync agentledger metrics study
~~~

Use `deny` instead of `approve` to reject it. The same vote can be submitted twice. A conflicting vote is rejected. The actor name is a local record of who made the decision. There is no authentication server.

Approval applies to this run, named step, proposed action and policy version. The worker checks it again before admitting a publication. A changed policy or an expired approval can stop execution. A worker may still have sent the earlier request, so changing permission cannot undo an external action.

## Recover a job that is stuck

Here is a safe way to try the operator workflow. Both examples use new temporary files, so they do not touch earlier jobs.

~~~sh
uv run --no-sync python examples/recovery.py
uv run --no-sync python examples/inbox.py
~~~

The first example lets the worker check a receipt automatically. The second deliberately gives it no automatic retry permission. The publisher saves the report and drops the reply. A separate operator opens the database and looks for proof.

~~~text
After losing the reply blocked
Waiting for review 1
Receipt lookup confirmed
After resuming completed
Creation requests 1
Publications 1
~~~

For your own local jobs, start with `agentledger inbox`. It lists pending approvals and unresolved external actions without printing the report body. You have two choices when you need a receipt.

~~~sh
uv run --no-sync agentledger reconcile study publish
uv run --no-sync agentledger sweep --limit 10
~~~

These are operator commands for **blocked or cancelled work**. A completed `study` does not need them. The first checks one step. The second checks a batch. Neither command asks the publisher to create anything. A confirmed blocked job returns to the queue. A cancelled job stays cancelled. An unavailable receipt leaves the outcome unresolved. The sweep returns a nonzero exit code if anything in its batch remains unresolved.

A publisher can forget past operations if someone replaces the database. In review we reproduced a duplicate with the old implementation by putting an empty database at the same path. The current sample publisher stores a persistent identity. The runtime checks the binding and the publisher checks the identity again during the write. Replacing the file now stops recovery. An old copy that still carries the same identity is a separate risk. Keep backups and external state consistent.

## Try another workload

Replace `report` in `agentledger submit study report` with one of these values. Give each example a fresh job ID. Use `agentledger run ID` again after a retry becomes due.

| Example | What the agent does | What to check |
|---|---|---|
| `demo` | Saves three small results in order | The last value is `[1, 2]` |
| `report` | Plans, reads, extracts, drafts, checks and waits for permission | The reviewed text includes 17 samples |
| `coding` | Corrects a known arithmetic mistake in a disposable file | Only a fixed check runs. The model cannot run shell commands. |
| `database` | Increases a synthetic balance and writes a local record | A local record and completion share a transaction. Publication uses a separate database. |
| `human` | Proposes an action and waits for a vote | Close the worker before you approve it |
| `parallel` | Starts three small tasks and makes one fail temporarily | Two successes survive. The final list stays in the same order. |
| `long` | Mixes 10 scripted model, tool, computation and publication steps | Use `workloads.long_run(50)` in Python for a longer plan, up to 500 steps |

See [the working examples](src/agentledger/workloads.py). The model can return scripted outputs and simulate delays, lost responses, rate limits and outages. Calls with the same step name in two different jobs are counted separately. The optional Ollama client uses a local server. It was outside this test campaign.

## Command reference

The examples below omit `uv run --no-sync` for space. You can add that prefix when running from the checkout. Use `agentledger --help` and `agentledger fault --help` for the available arguments.

| Command | Use it when you want to… |
|---|---|
| `agentledger init` or `doctor` | Create the local database and see what is installed |
| `agentledger demo first` | Submit and run a small three-step job |
| `agentledger submit ID EXAMPLE` | Save a job for later |
| `agentledger run ID` | Run or resume one eligible job |
| `agentledger worker --concurrency 2` | Keep polling for work with two slots. Ctrl+C stops new polls and waits for active work. |
| `agentledger status ID` | See the current status and saved results |
| `agentledger validate ID` | Verify database integrity and check the history against saved results |
| `agentledger metrics ID` | Count events such as attempts, decisions and completions |
| `agentledger approvals ID` | Read the proposed action and its fingerprint |
| `agentledger cancel ID` | Stop the job from starting new work |
| `agentledger effects ID` | Inspect external calls and recorded receipts |
| `agentledger inbox --limit 20` | List work awaiting a decision or proof. Use `--after ID` for the next page. |
| `agentledger sweep --limit 20` | Check receipts for unresolved work and record confirmed outcomes |
| `agentledger backup snapshot.db` | Take a consistent workflow backup to a new filename |
| `agentledger fault capabilities` | List the failure points each adapter supports |

The default files are `ledger.db` and `ledger.db.provider.db`. Put options before the command, for example `agentledger --db research.db --compact status study`. The CLI chooses the companion publisher file by adding `.provider.db` to the selected path. The SDK allows an explicit destination.

### Read a failure trace

| Field | Question it answers |
|---|---|
| `scenario` | Which application, recovery rule and failure point did we choose? |
| `fired` and `exitcode` | Did a worker actually terminate? |
| `at_kill.effects` | What was already saved when the worker died? |
| `evidence.requests` | How many times did the application ask for a write? |
| `evidence.effects` | How many rows exist, and which contents did the publisher store? |
| `receipts` | Which external results did the application return? |
| `events` | Which decisions did the AgentLedger runtime record? External adapters have their own histories. |
| `violations` | Which safety checks failed? |
| `same_class` | Did a fresh replay produce the same type of outcome and the same failed checks? |

A missed kill is inconclusive. An unsupported scenario is outside the selected adapter's capabilities. Neither counts as a passing crash test. A safe block means work remains unfinished. The [field guide](docs/failurelab.md) explains the full list of outcomes.

### Write your own scenario

Save the following as `my-crash.json`. This example asks for a kill after the second publication has committed but before the worker receives its result.

~~~json
{
  "name": "my-second-write",
  "framework": "ledger",
  "contract": "idempotent",
  "expected_effects": 2,
  "barrier": "provider_commit",
  "occurrence": 2,
  "deadline": 30
}
~~~

~~~sh
uv run --no-sync agentledger fault run my-crash.json --output my-crash-trace.json
uv run --no-sync agentledger fault audit my-crash-trace.json
~~~

This small format selects built-in synthetic actions. It does not run code from JSON. To test a different application, implement an [adapter](src/agentledger/failurelab/adapters.py), give it a separate destination and define the expected final state in the [checker](src/agentledger/failurelab/audit.py). Include a deliberately broken case so someone else can see the checker catch it.

## What is guaranteed and what can still go wrong

* **A saved step can be reused.** A crash before its result commits can cause it to run again. An interrupted model call may still cost money.
* **A late worker cannot overwrite a replacement through the normal runtime API.** Each takeover gets a higher ownership number. The database checks that number before accepting a result. An outside service needs its own protection.
* **A retry key has a lifetime.** When the provider may have forgotten it, repeating the request may create another record. An absent receipt can mean the publisher has not made it visible yet.
* **Cancellation stops future work.** A request that already left the worker can finish later. Check the publisher before assuming it did nothing.
* **A local transaction has a limited reach.** SQLite can save a local business record and a step result together. A second database or HTTP server commits independently.
* **The files contain private data.** Plans, approvals and results are readable in SQLite. Use synthetic data for shared experiments. The hashes help catch mistakes. Anyone who can replace both the evidence and its hashes can change the story.

Keep active databases on a local disk. Under WSL2 use a Linux directory for active workloads. Stop workers before restoring a backup. Restoring the workflow file does not restore the publisher. Never point the fault harness at a live account.

This is a single-host research project. Docker was unavailable locally, so the optional [Compose fixture](compose.yaml) remains unverified. The HTTP experiments used a real local socket. PostgreSQL, multi-region recovery, a hostile-code sandbox and production reliability guarantees remain outside scope.

[Architecture](docs/architecture.md) · [Guarantees](docs/guarantees.md) · [Threat model](docs/threat-model.md) · [Limitations](docs/limitations.md)

## How to check the research

### Verify the data or collect your own

~~~sh
uv run --no-sync python benchmarks/verify.py results/raw/29d428f70bdf46568bb9f2bff8570f7e
uv run --no-sync agentledger benchmark report results/raw/29d428f70bdf46568bb9f2bff8570f7e
uv run --no-sync python benchmarks/metrics.py results/raw/29d428f70bdf46568bb9f2bff8570f7e
uv run --no-sync agentledger benchmark run results/raw
~~~

Only the final command starts a new campaign. Run it from a clean checkout with the optional packages installed. It creates a new folder and prints its ID. Each folder includes the exact source revision, package versions, machine details, settings, trial records, worker batches and takeover results. The verifier checks the published experiment design. Timings are measurements, so another computer will produce different values.

The [original data](results/raw/a6b61a9621b94b509376d9bacb09069b) remains available. It used a different dependency lock and older trace format. The verifier uses [the original lock](benchmarks/pilot.lock) for that revision. The newer trace audit needs the content and receipt fields that first appeared in format 2.

### Run the test pipeline locally

~~~sh
uv run --no-sync python -m pytest -q
uv run --no-sync ruff check src tests benchmarks models examples
uv run --no-sync mypy src
uv run --no-sync python models/explore.py
uv audit --locked
uv build
~~~

The model explores possible orders of events with two workers and one external operation. Try the [saved counterexamples](models/evidence.json) to see what happens when protections are removed. A successful search covers that small model. It cannot prove every possible execution of the Python code.

### What influenced the design

[Song Xu's fault-injection study](https://arxiv.org/abs/2611.23353) examines what happens when a caller cannot confirm a tool action. [Artem Trofimov and Boris Novikov](https://arxiv.org/abs/2611.31554) study harmful recoveries beyond simple duplication. Our wrong-content and missing-publication controls test small examples of why final state matters. [Jiapeng Li's work](https://arxiv.org/abs/2611.23307) also raises the issue of late writes.

[Restate](https://restate.dev/blog/durable-ai-loops-fault-tolerance-across-frameworks-and-without-handcuffs), [DBOS](https://docs.dbos.dev/production/workflow-recovery), [Temporal](https://docs.temporal.io/activity-definition), [Inngest](https://www.inngest.com/docs/durable-execution/best-practices) and [LangGraph](https://docs.langchain.com/oss/python/langgraph/persistence) offer established ways to save progress or recover work. [Agent Durability Lab](https://github.com/sjarmak/agent-durability-lab) already uses precise failure points and unsafe controls. The useful thing to take from this repository is a small test you can run, challenge and adapt to your own application.

[Research notes](docs/research/recovery-review.md) · [Literature review](docs/research/literature-review.md) · [Experimental design](docs/methodology.md) · [Acceptance evidence](docs/acceptance.md) · [Engineering log](PROJECT_STATUS.md)

## Troubleshooting

| Symptom | What to check |
|---|---|
| The suite says the output folder exists | Use a fresh folder. Existing evidence is preserved. |
| The graph or DBOS case is unsupported | Run `uv sync --locked --all-extras` and check `agentledger doctor`. Use a single publication for these adapters. |
| A workflow stays in approval | Read the action and fingerprint, submit a matching vote and run the job again |
| A job stays blocked | Look at `effects` and `inbox`. Confirm the original destination is available. Never create another job just to bypass the block. |
| A replay is inconclusive | Check whether the requested point was reached. A second occurrence requires a workload that can reach it twice. |
| You see `destination changed` | Stop. Check that the worker is using the original publisher and database. Preserve both files before investigating. |
| A command returns code 1 | Read the outcome. A deliberate unsafe control should fail. A sweep may still have unresolved items. |
| A command returns code 2 | Check the arguments, file paths, JSON and installed packages |

## Contributing and citation

A useful contribution is a small example of a recovery decision that appeared safe but changed the wrong thing. Include the code revision, operating system, Python and SQLite versions, a minimal synthetic scenario, what you expected, what actually happened and a sanitized trace. Please leave out private prompts and live database files.

For a code change, add a failing regression test first. Keep the unsafe control and explain the conditions under which your fix works. Run the pipeline above. See [candidate integrations](docs/research/upstream-opportunities.md) and [maintenance guidance](AGENTS.md).

AgentLedger is available under the [MIT License](LICENSE). Use [CITATION.cff](CITATION.cff) to cite the software. For measurements include the exact experiment ID and source revision.
