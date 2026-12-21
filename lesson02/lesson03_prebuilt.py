from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition

@tool
def get_mock_weather(city: str) -> str:
    "Return mock weather for a city, not live weather."
    return f"模拟数据：{city} 晴，25°C；不是实时天气。"

def check(state: MessagesState):
    return {}

graph = StateGraph(MessagesState)
graph.add_node("check", check)
graph.add_node("tools", ToolNode([get_mock_weather]))
graph.add_edge(START, "check")
graph.add_conditional_edges("check", tools_condition)
graph.add_edge("tools", END)
app = graph.compile()

no_call = AIMessage(content="你好")
fake_call = {"name": "get_mock_weather", "args": {"city": "北京"}, "id": "demo-1", "type": "tool_call"}
with_call = AIMessage(content="", tool_calls=[fake_call])

for label, msg in [("无调用", no_call), ("有调用", with_call)]:
    print(label, "路由:", tools_condition({"messages": [msg]}))
    result = app.invoke({"messages": [msg]})
    for message in result["messages"]:
        print(message.type, message.content, getattr(message, "tool_call_id", ""))
