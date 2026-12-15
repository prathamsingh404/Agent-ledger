# Execution and recovery

## Program

A run ID is a single execution namespace. The plan is a sequence of explicit names. Use stable keys such as `section.3.extract` for loops, materialized before submission. A reference like `{"$":"draft"}` resolves to one earlier committed value. That shape is reserved. The plan cannot branch on unrecorded orchestration code. Values that would otherwise depend on UUIDs, time, random choices, the environment or a file should be supplied as concrete plan values or returned by a trusted versioned read step. Unfinished reads may observe changes.

Canonical JSON sorts object keys, retains list order and distinguishes numbers as serialized by this Python version. It rejects non-string keys, non-finite numbers, unsupported types and encoded values above 1 MiB. This is Python-local canonicalization. The plan hash includes step options. The request digest also includes resolved arguments. In the follow-up implementation a separate binding identifies the destination and its persistent generation. The HTTP adapter discovers the generation before the first claim, sends it with each request, and the destination verifies it again within a write transaction. The same DB restored to an earlier generation-preserving snapshot still requires manual reconciliation. An operation ID hashes a domain marker, run ID and step key. A provider key reuses this stable identity. Attempt and decision IDs are fresh. One namespace must be unique for all clients sharing a destination.

## Transactions

The schema versions in src/agentledger/*.sql use PRAGMA user_version. A single runs row combines queue entry, clock, owner and monotonically increasing epoch. A write uses BEGIN IMMEDIATE, with SQLite foreign keys, DELETE journal and synchronous FULL. Busy wait defaults to three seconds. One local writer serializes acquisition, grant, cancel and completion. Due time, creation and ID break ties. Long provider work happens outside the transaction.

| Current state | Actor and transition |
|---|---|
| New ID | submit queues once. Same plan is a no-op. Changed plan raises Divergence. |
| queued or expired running | A worker validates events, claims and increments epoch. |
| running | Owned attempt can finish, fail, block, enqueue a bounded retry, or suspend for an approval or timer. |
| approval | Matching grant queues. Denial or observed expiration fails. |
| timer | First polling claim at or after the deadline queues the work. |
| blocked | Operator can confirm a specific receipt and resume. Absence preserves the block. |
| Any nonterminal state | A local cancel transaction wins if it commits first. |
| completed, cancelled, failed | No new claim or status overwrite. A cancelled run can record a late operator receipt. |

Attempts and retries are events. A step is unfinished until a unique steps row and CompletedStep event commit together. The workflow may still be running at that point. A final separate transition marks completion. Durable timers consume no live thread. The worker polls and renews at one third of the lease. A stale or expired owner fails the next fenced write. An admitted call can still reach an unrelated service. Use a destination contract even with fencing.

Run state and result rows are authoritative. Admission verifies contiguous events, hashes, schema, plan, final status, completed step fingerprints and result digests, and compares the effect projection. Events carry hashes instead of copies of results. Complete event-only database reconstruction is impossible. The result consistency check in FailureLab is additional to the storage guard. The checks do not validate every ancillary field against history.

## Effect state and authorization

1. Prepare an intent with immutable operation identity and fingerprint. A crash here is safe to resume before admission.
2. Evaluate policy and record a dispatch or lookup in the ownership transaction. From this point the send may have happened. A separate request ID identifies each trip to the destination.
3. A matching receipt commits confirmation and step completion together. A definite rejection applies only to the rejected attempt. Timeouts, dropped sockets and malformed results preserve ambiguity.
4. With an unexpired idempotent contract, reuse the key. The finite synthetic adapter also checks the original deadline at arrival. With reconciliation, query for a single visible receipt with the right fingerprint. With unknown, non-idempotent or compensatable semantics, stop on ambiguity. There is no implicit refund. The sample withdrawal records a new approved publication describing the correction.
5. A local transactional step instead inserts its record in the completion transaction. Its uniqueness constraint does not extend to other databases.

Grants apply to a run, key, resolved fingerprint, grant policy and wall-clock horizon. Approval is attached to the action. A dispatch checks it again. Denial and expiry do not grant a replacement action. A trusted operator can still query receipts. Policy version is configured by the host and must be coordinated across workers. Cancellation fences future writes and dispatch admissions. Local work cooperates at step boundaries. An already admitted send can finish after cancellation. Its state stays unknown until an explicit lookup confirms it. Completion first leaves the terminal status unchanged.

## Parallelism and time

Parallel steps are bounded to 32 scripted branches and four worker threads per join. Child identity is run, parent and child key. Persist each success and record completion order, then join all results in lexical key order. A failed branch allows siblings to finish. The next attempt skips committed branches. Cancellation invalidates later admissions and writes. Running threads may drain. The standard worker uses one poll loop per concurrency slot. Stop suppresses the next poll and waits for active calls.

Retry limits count admitted attempts including interrupted calls. Defaults are three attempts, zero delay and zero jitter. Nonzero base uses exponential doubling capped at 60 seconds, reduced by an optional jitter fraction. The chosen due timestamp persists. A run has a 10,000-claim guard and up to 1,000 named steps. These bounds do not preempt hung code. Persistent due times use host wall time. Durations in the campaign use monotonic time.
