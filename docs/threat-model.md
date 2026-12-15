# Trust and data boundaries

Use on a trusted local machine with an isolated, private working directory. The operator, provider adapter, filesystem, clock, code, tool registrations and database are trusted. Anyone with database access can read or rewrite workflows, grant permission or corrupt state. The actor string is a local attribution field. Neither checksums nor lease epochs authenticate anyone.

Use only synthetic data in examples, fault runs and exported traces. Plans and results contain recoverable content in clear text. Status and approval inspection intentionally reveal it. Journal and provider evidence avoid prompt bodies but include IDs, times and digests, which can still be sensitive. Never put secrets in keys, arguments, prompts or actor names. Configure access and cleanup at the host level. A backup contains the same sensitive material.

Inputs are bounded JSON, parameterized SQL and explicitly named tools. The patch example creates its own directory and only touches a fixed file. Its check evaluates a known arithmetic relation. No shell, arbitrary patch execution, untrusted pickle loading or outbound publication tool is provided. Python handlers have full host privileges. Tool duration is checked on return. Isolate untrusted code outside this system.

The HTTP fixture is an unauthenticated test service with a fixed loopback client. Compose binds to localhost and the server listens on the container network. Do not publish its port externally or run it on an untrusted shared network. Use fresh destinations. Synthetic fault injection creates private temporary databases and kills only its own child. The optional Ollama client calls the local chat API. Review model provenance and local server behavior before using it.
