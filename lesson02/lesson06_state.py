from typing import Annotated, TypedDict
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

class State(TypedDict):
    messages: Annotated[list, add_messages]
    topic: str
    turns: int

def chatbot(state: State):
    turn = state["turns"] + 1
    reply = f"主题：{state['topic']}；第 {turn} 轮"
    return {"turns": turn, "messages": [AIMessage(content=reply)]}

builder = StateGraph(State)
builder.add_node("chatbot", chatbot)
builder.add_edge(START, "chatbot")
builder.add_edge("chatbot", END)
app = builder.compile()

result = app.invoke({"messages": [HumanMessage(content="开始")], "topic": "LangGraph", "turns": 5})
print("topic:", result["topic"], "turns:", result["turns"])
for message in result["messages"]:
    print(message.type, message.content)