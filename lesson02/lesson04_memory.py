from langchain_core.messages import HumanMessage, AIMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, MessagesState, START, END

def chatbot(state: MessagesState):
    human_messages = [m for m in state["messages"] if m.type == "human"]
    return {"messages": [AIMessage(content=f"模拟回复：本线程有 {len(human_messages)} 条用户消息")]}

builder = StateGraph(MessagesState)
builder.add_node("chatbot", chatbot)
builder.add_edge(START, "chatbot")
builder.add_edge("chatbot", END)
memory = MemorySaver()
app = builder.compile(checkpointer=memory)

a = {"configurable": {"thread_id": "A"}}
b = {"configurable": {"thread_id": "B"}}

def run_turn(user_text, config):
    result = app.invoke({"messages": [HumanMessage(content=user_text)]}, config)
    print("\n线程", config["configurable"]["thread_id"])
    for m in result["messages"]:
        print(m.type, m.content)

run_turn("我叫小明", a)
run_turn("第二轮", b)
run_turn("你好", b)

print("A 快照消息数:", len(app.get_state(a).values["messages"]))
print("B 快照消息数:", len(app.get_state(b).values["messages"]))
print(app.get_state(b).next)