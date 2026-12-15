# Ecosystem compared on 2026-12-15

Repository links refer to live project descriptions and selected README material, without a pinned checkout or source audit. Organization is the linked owner. Dates for evolving docs are unspecified. Only the adapter in the lockfile is a measured external comparison.

| Project and material | Useful boundary and choice |
|---|---|
| [Restate](https://github.com/restatedev/restate), [AI examples](https://github.com/restatedev/ai-examples), [design post](https://restate.dev/blog/why-we-built-restate) | Journaled calls and waits already address durable orchestration. Keep the oracle outside the engine. |
| [Temporal](https://github.com/temporalio/temporal), [Python SDK](https://github.com/temporalio/sdk-python), [workflow definitions](https://docs.temporal.io/workflow-definition) | Separate deterministic decisions from retryable activities. Signals, timeouts and cancellation do not establish a remote receipt. Reject changed plans. |
| [DBOS](https://github.com/dbos-inc/dbos-transact-py), [transactions](https://docs.dbos.dev/python/tutorials/transaction-tutorial) | Database-local effects motivate our atomic insert. A second database changes the problem. |
| [Inngest](https://github.com/inngest/inngest), [durable execution](https://www.inngest.com/docs/durable-execution) and [Trigger.dev](https://github.com/triggerdotdev/trigger.dev) | Persistent steps, retries and long tasks are established. Use explicit logical names. No comparison of hosted scheduling. |
| [LangGraph](https://github.com/langchain-ai/langgraph), [persistence](https://docs.langchain.com/oss/python/langgraph/persistence), [issue 9106](https://github.com/langchain-ai/langgraph/issues/9106) | SQLite saver, thread and node boundaries enable a CPU-only matched comparison. The issue report on sibling replay motivates counting actual invocations. No inference about current bugs. |
| [FoundationDB](https://github.com/apple/foundationdb), [TigerBeetle](https://github.com/tigerbeetle/tigerbeetle), [Antithesis](https://antithesis.com/docs/) | Scope deterministic claims to controlled components. No distributed simulation or vendor tooling assumed. |
| [Jepsen](https://github.com/jepsen-io/jepsen), [Toxiproxy](https://github.com/Shopify/toxiproxy) | Independent histories and network faults have different roles. Use a real separate database and controlled response loss. |
| [TLA+ tools](https://github.com/tlaplus/tlaplus), [Hypothesis](https://github.com/HypothesisWorks/hypothesis) | Exhaust a finite graph separately from generated tests of code. |
