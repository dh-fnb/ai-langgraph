import argparse
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from ticket_workflow import build_graph


def main() -> None:
    parser = argparse.ArgumentParser(description="用 SQLite 保存工单图的检查点")
    parser.add_argument("--db", type=Path, default=Path("ticket_checkpoints.sqlite"))
    commands = parser.add_subparsers(dest="action", required=True)

    start = commands.add_parser("start", help="提交一笔新工单")
    start.add_argument("thread_id")
    start.add_argument("text")

    inspect = commands.add_parser("inspect", help="读取工单的最新检查点")
    inspect.add_argument("thread_id")

    resume = commands.add_parser("resume", help="提交人工审批结果")
    resume.add_argument("thread_id")
    resume.add_argument("decision", choices=("approve", "reject"))

    args = parser.parse_args()
    if args.action != "start" and not args.db.is_file():
        parser.error(f"找不到检查点数据库：{args.db}")

    config = {"configurable": {"thread_id": args.thread_id}}
    with SqliteSaver.from_conn_string(str(args.db)) as checkpointer:
        graph = build_graph(checkpointer)
        snapshot = graph.get_state(config)

        if args.action == "start":
            if snapshot.created_at is not None:
                parser.error("该 thread_id 已经有工单，请为新工单选择另一个 ID")
            graph_input = {"text": args.text, "history": []}
        elif args.action == "resume":
            if not snapshot.interrupts:
                parser.error("该 thread_id 当前没有待审批的工单")
            graph_input = Command(resume=args.decision == "approve")
        else:
            if snapshot.created_at is None:
                parser.error("找不到该 thread_id 对应的工单")
            print("检查点状态", snapshot.values)
            print("待执行节点", snapshot.next)
            for pending in snapshot.interrupts:
                print("等待人工审批", pending.value)
            return

        result = graph.invoke(graph_input, config, durability="sync", version="v2")
        print("工单状态", result.value)
        for pending in result.interrupts:
            print("等待人工审批", pending.value)


if __name__ == "__main__":
    main()
