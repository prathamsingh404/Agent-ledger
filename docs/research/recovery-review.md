# Follow-up evidence review · 15 December 2026

All links accessed on the date above. Research scope is the listed abstracts and documentation excerpts. No paper replication or endorsement is implied.

## Research that changed the tests

* Song Xu, [Idempotency Is Not Recovery](https://arxiv.org/abs/2611.23353), November 2026, v2 abstract. A separate target oracle, crash testing and reconciliation already appear together. Record a committed write without a receipt as a distinct unresolved case. Avoid priority claims.
* Artem Trofimov and Boris Novikov, [Agent Recovery Gone Wrong](https://arxiv.org/abs/2611.31554), November 2026, abstract. An incorrect first write can hurt even with the expected count. Check the intended body against the destination and include a wrong-write control.
* Jiapeng Li, [Checking Retry Transparency in Agent Tools](https://arxiv.org/abs/2611.23307), November 2026, abstract. Late writes matter. Check the destination generation inside its transaction. Generation checking does not prove ordering among different operations.
* Sahil Suneja et al., [Measuring Session State Recovery for Crashed LLM Agents](https://arxiv.org/abs/2612.00477), November 2026, abstract. Preserving observations affects rework. Count each run separately. The local scripted model does not model conversation fidelity.

## Engineering teams and what they could check

* [Restate's agent loops](https://restate.dev/blog/durable-ai-loops-fault-tolerance-across-frameworks-and-without-handcuffs) by Stephan Ewen, Giselle van Dongen and Igal Shilman. Can a portable fixture show which calls repeat at a common boundary? Test the claim across adapters and leave runtime-specific internals out of the oracle.
* [DBOS](https://www.dbos.dev/about) describes its roots with Mike Stonebraker and MIT and Stanford researchers. Its [recovery guide](https://docs.dbos.dev/production/workflow-recovery) and [human approval application](https://docs.dbos.dev/python/examples/agent-inbox) motivate measuring recovery with real persisted workflow steps and giving operators a queue of unresolved work.
* [Inngest best practices](https://www.inngest.com/docs/durable-execution/best-practices) and [Temporal activity definitions](https://docs.temporal.io/activity-definition) discuss duplicate execution and making external actions safe. A stable key only works in a destination that retains its memory. Include an example where replacing the service at the same address loses that memory.

These are technical connections, not evidence of a company's internal needs, hiring intent or interest. No one was contacted.

## Reproductions at 2b35970

The original 72 tests passed. Separate probes in temporary databases exposed three gaps. Replacing the provider file at the same path after a lost reply produced a second publication. A result with an unrelated operation ID and a single physical row passed the old count check. Two runs with the same model step name shared the scripted fault counter. The first queued after a lost reply and the second incorrectly completed immediately. These failures motivate the regressions in the follow-up commits.
