from collections.abc import Callable
from typing import NotRequired, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import RetryPolicy


class CheckoutState(TypedDict):
    postal_code: str
    normalized_code: NotRequired[str]
    shipping_cents: NotRequired[int]
    summary: NotRequired[str]


class RateServiceUnavailable(ConnectionError):
    """模拟运费服务的临时故障。"""


def validate_address(state: CheckoutState) -> dict:
    postal_code = state["postal_code"].strip()
    if not postal_code:
        raise ValueError("请输入邮编")
    print("地址校验完成", postal_code)
    return {"normalized_code": postal_code}


def summarize(state: CheckoutState) -> dict:
    return {"summary": f"邮编 {state['normalized_code']}，运费 {state['shipping_cents']} 分"}


def build_graph(fetch_quote: Callable[[CheckoutState, Runtime], dict]):
    builder = StateGraph(CheckoutState)
    builder.add_node("validate_address", validate_address)
    builder.add_node(
        "fetch_quote",
        fetch_quote,
        retry_policy=RetryPolicy(
            max_attempts=2,
            initial_interval=0.1,
            jitter=False,
            retry_on=RateServiceUnavailable,
        ),
    )
    builder.add_node("summarize", summarize)
    builder.add_edge(START, "validate_address")
    builder.add_edge(START, "fetch_quote")
    builder.add_edge(["validate_address", "fetch_quote"], "summarize")
    builder.add_edge("summarize", END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    request_count = 0

    def fetch_quote(state: CheckoutState, runtime: Runtime) -> dict:
        nonlocal request_count
        request_count += 1
        print(f"运费请求 #{request_count}，本次运行尝试 #{runtime.execution_info.node_attempt}")
        if request_count <= 3:
            raise RateServiceUnavailable("模拟运费服务暂时不可用")
        return {"shipping_cents": 1600}

    graph = build_graph(fetch_quote)
    config = {"configurable": {"thread_id": "checkout-retry"}}
    try:
        graph.invoke({"postal_code": " 200000 "}, config, durability="sync")
    except RateServiceUnavailable as error:
        print("第一次运行结束", error)

    checkpoint = graph.get_state(config)
    print("检查点已有邮编", checkpoint.values["normalized_code"])
    print("待执行节点", checkpoint.next)

    for update in graph.stream(None, config, durability="sync", stream_mode="updates"):
        print("恢复时的状态更新", update)
    print("恢复后", graph.get_state(config).values["summary"])


if __name__ == "__main__":
    main()
