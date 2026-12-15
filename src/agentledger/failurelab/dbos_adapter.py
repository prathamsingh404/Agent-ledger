"""Two DBOS steps. The replacement observes automatic recovery, never a new workflow."""

from dbos import DBOS, DBOSConfig, SetWorkflowID, WorkflowHandle

from .adapters import prepare, publish


def dbos_app(path, s, d, hook):
    config: DBOSConfig = {
        "name": "agentledger-lab",
        "system_database_url": f"sqlite:///{(path / 'dbos.sqlite').as_posix()}",
        "application_version": "1",
        "executor_id": "local",
        "run_admin_server": False,
        "enable_otlp": False,
        "log_level": "ERROR",
    }
    DBOS(config=config)

    @DBOS.step()
    def research() -> str:
        return prepare(d)

    @DBOS.step()
    def post(facts: str) -> dict:
        hook("after_plan", "facts")
        return publish(s, d, facts, hook)

    @DBOS.workflow()
    def application() -> dict:
        return post(research())

    DBOS.launch()
    try:
        hook("ready", "trial")
        resuming = DBOS.get_workflow_status("trial") is not None
        if resuming:
            handle: WorkflowHandle[dict] = DBOS.retrieve_workflow("trial")
            result = handle.get_result()
        else:
            with SetWorkflowID("trial"):
                result = application()
        if not result.get("receipt"):
            raise ValueError("missing DBOS receipt")
        return {
            "status": "completed",
            "resumed": resuming,
            "results": {"publish": result},
        }
    finally:
        DBOS.destroy()
