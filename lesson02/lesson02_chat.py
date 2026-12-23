from typing import Annotated, TypedDict
from langchain_core.messages import HumanMessage
from langchain_core.messages import AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
class State(TypedDict):
    messages: Annotated[list, add_messages]

def chatbot(state: State):
    return {"messages": [AIMessage(content="你好！这是模拟回复。")]}

graph = StateGraph(State)
graph.add_node("chatbot", chatbot)
graph.add_edge(START, "chatbot")
graph.add_edge("chatbot", END)
app = graph.compile()

result = app.invoke({"messages": [HumanMessage(content="谢谢！")]})
for message in result["messages"]:
    print(message.type, message.content)
print(result)