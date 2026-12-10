import argparse

from langgraph_sdk import get_sync_client
from langgraph_sdk.client import SyncLangGraphClient


def exercise(client: SyncLangGraphClient, approve: bool) -> None:
    thread_id = client.threads.create()["thread_id"]
    print("会话 ID", thread_id)

    client.runs.wait(
        thread_id,
        "support",
        input={"messages": [{"role": "user", "content": "查一下 A100 的物流"}]},
    )
    shipping = client.threads.get_state(thread_id)
    if shipping["values"].get("last_order_id") != "A100":
        raise RuntimeError("物流查询没有返回 A100 的运行状态")
    print("物流回复", shipping["values"]["messages"][-1]["content"])

    client.runs.wait(
        thread_id,
        "support",
        input={"messages": [{"role": "user", "content": "我想申请 A100 的退款"}]},
    )
    paused = client.threads.get_state(thread_id)
    if tuple(paused["next"]) != ("refunds",):
        raise RuntimeError(f"预期退款子图等待审批，实际待执行节点是 {paused['next']}")
    print("待执行节点", paused["next"])

    client.runs.wait(thread_id, "support", command={"resume": approve})
    completed = client.threads.get_state(thread_id)
    status = completed["values"].get("refund_status")
    expected = "approved" if approve else "rejected"
    if status != expected or completed["next"]:
        raise RuntimeError(f"预期完成审批并返回 {expected}，实际状态是 {status}")
    print("审批结果", status)


def main() -> None:
    parser = argparse.ArgumentParser(description="通过 LangGraph API 验证订单查询和退款审批")
    parser.add_argument("--reject", action="store_true", help="拒绝退款，默认批准")
    args = parser.parse_args()
    client = get_sync_client(url="http://127.0.0.1:2024")
    exercise(client, approve=not args.reject)


if __name__ == "__main__":
    main()
