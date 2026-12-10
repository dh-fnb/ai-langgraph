import argparse
import os
import re
from typing import Annotated, NotRequired
from uuid import uuid4

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import Command


class OrderState(MessagesState):
    last_order_id: NotRequired[str]


@tool
def lookup_order(order_id: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    """查询示例订单的物流状态。"""
    demo_orders = {"A100": "已发货", "A200": "待发货"}
    result = f"{order_id}：{demo_orders.get(order_id, '未查到订单')}"
    return Command(
        update={
            "last_order_id": order_id,
            "messages": [ToolMessage(result, tool_call_id=tool_call_id)],
        }
    )


def demo_model(state: OrderState) -> dict:
    messages = state["messages"]
    latest = messages[-1]
    if isinstance(latest, ToolMessage):
        return {"messages": [AIMessage(content=f"查询结果：{latest.content}")]}

    text = str(latest.content)
    match = re.search(r"(?<![A-Za-z0-9])A[0-9]{3}(?![A-Za-z0-9])", text)
    order_id = match.group() if match else None
    if not order_id and "再查" in text:
        order_id = state.get("last_order_id")

    if not order_id:
        return {"messages": [AIMessage(content="请提供订单编号，例如 A100。")]}

    return {
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "lookup_order", "args": {"order_id": order_id}, "id": str(uuid4())}
                ],
            )
        ]
    }


def build_graph(model: BaseChatModel | None = None):
    tools = [lookup_order]
    assistant = demo_model
    if model is not None:
        model_with_tools = model.bind_tools(tools, parallel_tool_calls=False)
        instructions = SystemMessage(
            content=(
                "你是示例订单的物流助手。查询订单时先调用 lookup_order，再根据结果用中文回复。"
                "如果用户要再次查询，可沿用对话中最近的订单号。"
                "没有可用的订单号时，请用户提供。"
            )
        )

        def call_model(state: OrderState) -> dict:
            return {"messages": [model_with_tools.invoke([instructions, *state["messages"]])]}

        assistant = call_model

    builder = StateGraph(OrderState)
    builder.add_node("assistant", assistant)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "assistant")
    builder.add_conditional_edges("assistant", tools_condition)
    builder.add_edge("tools", "assistant")
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    parser = argparse.ArgumentParser(description="运行示例订单助手")
    parser.add_argument("--model", help="使用支持工具调用的 OpenAI 模型名称")
    args = parser.parse_args()

    model = None
    if args.model:
        if not os.getenv("OPENAI_API_KEY"):
            parser.error("使用 --model 前请在当前环境设置 OPENAI_API_KEY")
        try:
            from langchain_openai import ChatOpenAI
        except ImportError:
            parser.error("使用 --model 需要安装 langchain-openai")
        model = ChatOpenAI(model=args.model)

    graph = build_graph(model)
    examples = [
        ("conversation-1", "查询 A100 的物流状态"),
        ("conversation-1", "再查一次"),
        ("conversation-2", "再查一次"),
    ]
    for thread_id, question in examples:
        config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 12}
        result = graph.invoke({"messages": [HumanMessage(content=question)]}, config)
        print(f"[{thread_id}] {question} → {result['messages'][-1].content}")


if __name__ == "__main__":
    main()
