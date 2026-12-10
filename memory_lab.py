from dataclasses import dataclass
from operator import add
from typing import Annotated, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore


Delivery = Literal["pickup", "courier"]


class Remember(TypedDict):
    action: Literal["remember"]
    delivery: Delivery


class Recall(TypedDict):
    action: Literal["recall"]


class PreferenceState(TypedDict):
    request: Remember | Recall
    turns: Annotated[int, add]
    delivery: Delivery | None


@dataclass(frozen=True)
class UserContext:
    user_id: str


def read_or_save_preference(state: PreferenceState, runtime: Runtime[UserContext]) -> dict:
    if runtime.context is None or runtime.store is None:
        raise RuntimeError("此流程需要用户上下文和记忆存储")

    namespace = ("delivery_preferences", runtime.context.user_id)
    request = state["request"]
    if request["action"] == "remember":
        runtime.store.put(namespace, "preferred_method", {"method": request["delivery"]})

    saved = runtime.store.get(namespace, "preferred_method")
    return {"turns": 1, "delivery": saved.value["method"] if saved else None}


def build_graph():
    graph = StateGraph(PreferenceState, context_schema=UserContext)
    graph.add_node("preferences", read_or_save_preference)
    graph.add_edge(START, "preferences")
    graph.add_edge("preferences", END)
    return graph.compile(checkpointer=InMemorySaver(), store=InMemoryStore())


def main() -> None:
    graph = build_graph()
    examples = [
        ("alice", "checkout", {"action": "remember", "delivery": "pickup"}),
        ("alice", "checkout", {"action": "recall"}),
        ("alice", "new-order", {"action": "recall"}),
        ("bob", "checkout", {"action": "recall"}),
    ]
    for user, conversation, request in examples:
        thread_id = f"{user}/{conversation}"
        result = graph.invoke(
            {"request": request},
            {"configurable": {"thread_id": thread_id}},
            context=UserContext(user_id=user),
        )
        delivery = result["delivery"] or "未设置"
        print(f"{thread_id} 第 {result['turns']} 轮，配送偏好：{delivery}")


if __name__ == "__main__":
    main()
