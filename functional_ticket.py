from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task
from langgraph.types import Command

from ticket_workflow import TicketState, classify, resolve_general, review_refund


@task
def classify_ticket(ticket: TicketState) -> dict:
    print("执行分类任务")
    return classify(ticket)


def build_workflow():
    @entrypoint(checkpointer=InMemorySaver())
    def handle_ticket(text: str) -> TicketState:
        print("进入工单工作流")
        ticket: TicketState = {"text": text, "history": []}
        classification = classify_ticket(ticket).result()
        ticket.update(classification)

        if ticket["category"] == "refund":
            outcome = review_refund(ticket)
        else:
            outcome = resolve_general(ticket)

        ticket["status"] = outcome["status"]
        ticket["history"] += outcome["history"]
        return ticket

    return handle_ticket


def main() -> None:
    workflow = build_workflow()
    config = {"configurable": {"thread_id": "functional-refund"}}

    paused = workflow.invoke("我想申请退款", config, version="v2")
    print("等待人工审批", paused.interrupts[0].value)

    resumed = workflow.invoke(Command(resume=True), config, version="v2")
    print("恢复后", resumed.value)


if __name__ == "__main__":
    main()
