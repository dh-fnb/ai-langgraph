from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    score: int
    result: str


def add_bonus(state: State):
    return {"score": state["score"] + 5}  # 节点返回状态更新


def route(state: State) -> Literal["passed", "failed"]:
    return "passed" if state["score"] >= 60 else "failed"


def passed(state: State):
    return {"result": "通过"}


def failed(state: State):
    return {"result": "未通过"}


builder = StateGraph(State)
builder.add_node("add_bonus", add_bonus)
builder.add_node("passed", passed)
builder.add_node("failed", failed)

builder.add_edge(START, "add_bonus")             # 普通边
builder.add_conditional_edges("add_bonus", route)  # 条件边
builder.add_edge("passed", END)
builder.add_edge("failed", END)

graph = builder.compile()
print(graph.invoke({"score": 58, "result": ""}))
# {'score': 63, 'result': '通过'}