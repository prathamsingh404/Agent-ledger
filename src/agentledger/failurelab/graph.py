"""LangGraph application using a persistent thread and synchronous checkpoints."""
from typing import TypedDict
from langgraph.graph import StateGraph,START,END
from langgraph.checkpoint.sqlite import SqliteSaver
from .adapters import prepare,publish

class State(TypedDict,total=False):
    topic:str
    facts:str
    receipt:dict

def graph(path,s,d,hook):
    def research(state:State):
        return {"facts":prepare(d)}
    def post(state:State):
        hook("after_plan","facts")
        return {"receipt":publish(s,d,state["facts"],hook)}
    builder=StateGraph(State)
    builder.add_node("research",research)
    builder.add_node("post",post)
    builder.add_edge(START,"research")
    builder.add_edge("research","post")
    builder.add_edge("post",END)
    with SqliteSaver.from_conn_string(str(path/"graph.db")) as saver:
        app=builder.compile(checkpointer=saver)
        config={"configurable":{"thread_id":"trial"}}
        prior=app.get_state(config)
        hook("ready","trial")
        if "receipt" in prior.values:return {"status":"completed"}
        answer=app.invoke(None if prior.values else {"topic":"samples"},config,durability="sync")
        if "receipt" not in answer:raise ValueError("missing receipt")
        return {"status":"completed"}
