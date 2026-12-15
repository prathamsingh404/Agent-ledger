# 3. A receipt or an explicit stop

On 2026-12-15 reviewed [Stripe idempotent requests](https://docs.stripe.com/api/idempotent_requests) and AWS Builders' Library [Making retries safe](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) documentation excerpts, live pages. Revisited SQLite BEGIN IMMEDIATE. Parameter reuse and late arrival matter. The synthetic provider rejects changed requests and enforces an absolute deadline on arrival. Its storage serializes key checking with publication. An adapter ignoring that deadline cannot safely offer the finite contract here.

Intent means prepared. Dispatch means admitted, even if the call never reached the destination. Only a verified receipt means confirmed. Rejection of a later retry cannot disprove the first send. Invisible reconciliation results preserve ambiguity. Recovery decisions carry the observed state, contract, action and reason.
