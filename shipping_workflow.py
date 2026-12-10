from operator import add
from typing import Annotated, Literal, NotRequired, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


class Parcel(TypedDict):
    weight_grams: int
    remote: bool


class QuoteTask(TypedDict):
    position: int
    parcel: Parcel


class Quote(TypedDict):
    position: int
    cents: int


class OrderState(TypedDict):
    parcels: list[Parcel]
    quotes: Annotated[list[Quote], add]
    total_cents: NotRequired[int]


class RateState(Parcel):
    base_cents: NotRequired[int]
    quote_cents: NotRequired[int]


def base_rate(state: RateState) -> dict:
    grams = state["weight_grams"]
    if grams <= 0:
        raise ValueError("包裹重量必须大于零")
    kilos = (grams + 999) // 1000
    return {"base_cents": 800 + 300 * (kilos - 1)}


def remote_surcharge(state: RateState) -> dict:
    surcharge_cents = 500 if state["remote"] else 0
    return {"quote_cents": state["base_cents"] + surcharge_cents}


def dispatch(state: OrderState) -> list[Send] | Literal["summarize"]:
    if not state["parcels"]:
        return "summarize"
    return [
        Send("quote_parcel", {"position": position, "parcel": parcel})
        for position, parcel in enumerate(state["parcels"], start=1)
    ]


def summarize(state: OrderState) -> dict:
    return {"total_cents": sum(quote["cents"] for quote in state["quotes"])}


def build_graph():
    rate = StateGraph(RateState)
    rate.add_node("base_rate", base_rate)
    rate.add_node("remote_surcharge", remote_surcharge)
    rate.add_edge(START, "base_rate")
    rate.add_edge("base_rate", "remote_surcharge")
    rate.add_edge("remote_surcharge", END)
    rate_graph = rate.compile()

    def quote_parcel(task: QuoteTask) -> dict:
        result = rate_graph.invoke(task["parcel"])
        return {"quotes": [{"position": task["position"], "cents": result["quote_cents"]}]}

    order = StateGraph(OrderState)
    order.add_node("quote_parcel", quote_parcel)
    order.add_node("summarize", summarize)
    order.add_conditional_edges(START, dispatch, ["quote_parcel", "summarize"])
    order.add_edge("quote_parcel", "summarize")
    order.add_edge("summarize", END)
    return order.compile()


def main() -> None:
    graph = build_graph()
    order = {
        "parcels": [
            {"weight_grams": 500, "remote": False},
            {"weight_grams": 1700, "remote": True},
            {"weight_grams": 2500, "remote": False},
        ]
    }
    for event in graph.stream(order, stream_mode="updates", subgraphs=True, version="v2"):
        if event["ns"]:
            print("子图更新", event["data"])
        else:
            print("父图更新", event["data"])


if __name__ == "__main__":
    main()
