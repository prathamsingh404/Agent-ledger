# Maintaining AgentLedger

Read docs/architecture.md, PROJECT_STATUS.md, docs/research/research-log.md, the affected tests and docs/limitations.md before changing semantics. Check upstream contracts and installed versions. Reproduce defects in an isolated temporary directory. Preserve unsuccessful runs. Never point injections at existing state. Run pytest and static checks, update the phase log and describe unsupported cases. Never infer an external effect from workflow success. No paid APIs or external publication by default.
