# Possible contributions

No outreach, issues or pull requests have been sent.

| Project and subsystem | Evidence and possible contribution | Skills and uncertainty |
|---|---|---|
| [LangGraph](https://github.com/langchain-ai/langgraph), SqliteSaver and publication nodes | The same provider saw one keyed publication after two deliveries. Offer the two-node scenario as a documented application regression example. [Issue 9106](https://github.com/langchain-ai/langgraph/issues/9106) concerns a different parallel interrupt path. | Python, saver configuration and subprocess isolation. No upstream bug identified. Need a maintainer's assessment of test placement. |
| [Agent Durability Lab](https://github.com/sjarmak/agent-durability-lab), evidence fixtures | Share the creation-versus-receipt distinction and a delayed-visibility plus key-expiry case. Local cases block without replaying an uncertain operation. | Provider contracts, trace schemas. Confirm overlap and fixture interoperability before proposing changes. |
| [DBOS Python](https://github.com/dbos-inc/dbos-transact-py), local transactions versus external steps | Port the rollback case beside the independent HTTP publication fixture to make the transaction boundary observable. | Python, database isolation and adapter testing. The DBOS adapter recovered the pending workflow in two crash cases. No defect claim. Database-local DBOS writes were outside those cases. |
