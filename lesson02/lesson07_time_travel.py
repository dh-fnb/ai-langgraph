from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

class State(TypedDict):
    value: int
def add_one(state: State):
    print("执行 add_one")
    return {"value": state["value"] + 1}
def times_ten(state: State):
    print("执行 times_ten")
    return {"value": state["value"] * 10}
builder = StateGraph(State)
builder.add_node("add_one", add_one)
builder.add_node("times_ten", times_ten)
builder.add_edge(START, "add_one")
builder.add_edge("add_one", "times_ten")
builder.add_edge("times_ten", END)
app = builder.compile(checkpointer=MemorySaver())
config = {"configurable": {"thread_id": "replay-demo"}}
print("首次结果:", app.invoke({"value": 1}, config))
history = list(app.get_state_history(config))
for s in history:
    print("快照:", s.values.get("value"), s.next)
target = next(s for s in history if s.next == ("times_ten",))
print("选中:", target.values, target.next)
print("checkpoint_id:", target.config["configurable"]["checkpoint_id"])
print(app.invoke(None, target.config))
branch = app.update_state(target.config, {"value": 7}, as_node="add_one")
print(app.invoke(None, branch))
