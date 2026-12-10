from langchain_core.messages import HumanMessage

from order_assistant import build_graph


def main() -> None:
    graph = build_graph()
    thread = {"configurable": {"thread_id": "checkpoint-lab"}}
    graph.invoke(
        {"messages": [HumanMessage(content="查询 A100 的物流状态", id="order-request")]},
        config=thread,
    )
    original = graph.get_state(thread)
    print("原始结果", original.values["messages"][-1].content)

    history = list(graph.get_state_history(thread))
    print("检查点（由新到旧）")
    for snapshot in history:
        checkpoint_id = snapshot.config["configurable"]["checkpoint_id"]
        print(checkpoint_id, "待执行节点", snapshot.next)

    before_tool = next(snapshot for snapshot in history if snapshot.next == ("tools",))
    replay_steps = [
        node
        for update in graph.stream(None, config=before_tool.config, stream_mode="updates")
        for node in update
    ]
    print("从工具前重放", " → ".join(replay_steps))
    print("重放结果", graph.get_state(thread).values["messages"][-1].content)

    before_assistant = next(
        snapshot
        for snapshot in history
        if snapshot.next == ("assistant",) and len(snapshot.values["messages"]) == 1
    )
    fork = graph.update_state(
        before_assistant.config,
        {"messages": [HumanMessage(content="查询 A200 的物流状态", id="order-request")]},
    )
    forked_result = graph.invoke(None, config=fork)
    print("分叉结果", forked_result["messages"][-1].content)
    print("分叉的 last_order_id", forked_result["last_order_id"])

    original_result = graph.get_state(original.config).values
    print("按原检查点读取", original_result["messages"][-1].content)


if __name__ == "__main__":
    main()
