from typing import TypedDict
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, END, StateGraph
from langgraph.types import Command, interrupt

class State(TypedDict):
    question: str
    answer: str

def ask_human(state: State):
    print("进入ask_human")
    response = interrupt({"query": state["question"]})
    return {"answer": response["data"]}
builder = StateGraph(State)
builder.add_node("ask_human", ask_human)
builder.add_edge(START, "ask_human")
builder.add_edge("ask_human", END)
app = builder.compile(checkpointer=MemorySaver())

config = {"configurable": {"thread_id": "demo"}}
paused = app.invoke({"question": "请给一条学习建议"}, config)
print("中断信息:", paused.get("__interrupt__"))
print("暂停时 next:", app.get_state(config).next)
print("暂停时 values:", app.get_state(config).values)

answer = input("人工回复: ")
resumed = app.invoke(Command(resume={"data": answer}), config)
print("恢复结果:", resumed)
print("恢复后 next:", app.get_state(config).next)