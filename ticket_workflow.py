from operator import add
from typing import Annotated, Literal, NotRequired, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class TicketState(TypedDict):
    text: str
    category: NotRequired[Literal["refund", "general"]]
    status: NotRequired[Literal["resolved", "approved", "rejected"]]
    history: Annotated[list[str], add]


def classify(state: TicketState) -> dict:
    category = "refund" if "退款" in state["text"] else "general"
    return {"category": category, "history": [f"分类：{category}"]}


def route_ticket(state: TicketState) -> Literal["review_refund", "resolve_general"]:
    if state["category"] == "refund":
        return "review_refund"
    return "resolve_general"


def resolve_general(state: TicketState) -> dict:
    return {"status": "resolved", "history": ["普通工单已处理"]}


def review_refund(state: TicketState) -> dict:
    approved = interrupt({"question": "是否批准退款？", "ticket": state["text"]})
    if type(approved) is not bool:
        raise ValueError("审批结果必须是布尔值")
    status = "approved" if approved else "rejected"
    return {"status": status, "history": [f"人工审批：{status}"]}


def build_graph(checkpointer: BaseCheckpointSaver | None = None):
    builder = StateGraph(TicketState)
    builder.add_node("classify", classify)
    builder.add_node("resolve_general", resolve_general)
    builder.add_node("review_refund", review_refund)
    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", route_ticket)
    builder.add_edge("resolve_general", END)
    builder.add_edge("review_refund", END)
    return builder.compile(
        checkpointer=InMemorySaver() if checkpointer is None else checkpointer
    )


def main() -> None:
    graph = build_graph()
    general = {"configurable": {"thread_id": "general-demo"}}
    refund = {"configurable": {"thread_id": "refund-demo"}}

    print("普通工单的逐步更新")
    for update in graph.stream(
        {"text": "请问如何修改收货地址？", "history": []},
        config=general,
        stream_mode="updates",
    ):
        print(update)
    print("普通工单的最终状态", graph.get_state(general).values)

    paused = graph.invoke({"text": "我想申请退款", "history": []}, config=refund)
    print("退款工单暂停", paused["__interrupt__"][0].value)
    print("检查点中的待执行节点", graph.get_state(refund).next)

    resumed = graph.invoke(Command(resume=True), config=refund)
    print("退款工单恢复", resumed)


if __name__ == "__main__":
    main()
