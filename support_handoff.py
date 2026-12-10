from typing import Literal, NotRequired
from uuid import uuid4

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode, ToolRuntime, tools_condition
from langgraph.types import Command

from order_assistant import OrderState, demo_model, lookup_order
from ticket_workflow import review_refund


class SupportState(OrderState):
    refund_status: NotRequired[Literal["approved", "rejected"] | None]


@tool
def transfer_to_refunds(runtime: ToolRuntime) -> Command[Literal["refunds"]]:
    """将退款请求交给退款专员。"""
    tool_request = runtime.state["messages"][-1]
    receipt = ToolMessage("已交给退款专员", tool_call_id=runtime.tool_call_id)
    return Command(
        graph=Command.PARENT,
        goto="refunds",
        update={"messages": [tool_request, receipt], "refund_status": None},
    )


def order_agent(state: SupportState) -> dict:
    latest = state["messages"][-1]
    if isinstance(latest, HumanMessage) and "退款" in latest.text:
        return {
            "messages": [
                AIMessage(
                    content="",
                    tool_calls=[{"name": "transfer_to_refunds", "args": {}, "id": str(uuid4())}],
                )
            ]
        }
    return demo_model(state)


def refund_agent(state: SupportState) -> dict:
    request = next(
        message for message in reversed(state["messages"]) if isinstance(message, HumanMessage)
    )
    outcome = review_refund({"text": request.text, "history": []})
    status = outcome["status"]
    reply = "退款申请已批准。" if status == "approved" else "退款申请未获批准。"
    return {"refund_status": status, "messages": [AIMessage(content=reply)]}


def build_support_graph() -> StateGraph:
    orders = StateGraph(SupportState)
    orders.add_node("assistant", order_agent)
    orders.add_node("tools", ToolNode([lookup_order, transfer_to_refunds]))
    orders.add_edge(START, "assistant")
    orders.add_conditional_edges("assistant", tools_condition)
    orders.add_edge("tools", "assistant")

    refunds = StateGraph(SupportState)
    refunds.add_node("review", refund_agent)
    refunds.add_edge(START, "review")
    refunds.add_edge("review", END)

    support = StateGraph(SupportState)
    support.add_node("orders", orders.compile(), destinations=("refunds",))
    support.add_node("refunds", refunds.compile())
    support.add_edge(START, "orders")
    support.add_edge("refunds", END)
    return support


def build_graph():
    return build_support_graph().compile(checkpointer=InMemorySaver())


def main() -> None:
    graph = build_graph()
    config = {"configurable": {"thread_id": "support-demo"}}

    shipping = graph.invoke({"messages": [HumanMessage("查一下 A100 的物流")]}, config)
    print("订单助手", shipping["messages"][-1].text)

    paused = graph.invoke(
        {"messages": [HumanMessage("我想申请 A100 的退款")]}, config, version="v2"
    )
    print("交接工具回执", paused.value["messages"][-1].text)
    print("父图待执行节点", graph.get_state(config).next)
    print("等待人工审批", paused.interrupts[0].value)

    resumed = graph.invoke(Command(resume=True), config, version="v2")
    print("退款专员", resumed.value["messages"][-1].text)


if __name__ == "__main__":
    main()
