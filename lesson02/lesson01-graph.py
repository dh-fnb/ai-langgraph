from typing import TypedDict
from langgraph.graph import StateGraph
from langgraph.graph import START,END

class State(TypedDict):
    count: int

def add_one(state: State) -> State:
    return {"count": state["count"] + 10}
graph = StateGraph(State)
graph.add_node("add_one", add_one)
graph.add_edge(START, "add_one")
graph.add_edge("add_one", END)
app = graph.compile()
print(app.invoke({"count": 5}))




