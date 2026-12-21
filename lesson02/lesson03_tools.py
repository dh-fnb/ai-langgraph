import os
from typing import Annotated, TypedDict
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import START, END, StateGraph
from langgraph.graph.message import add_messages

class State(TypedDict):
    messages: Annotated[list, add_messages]

@tool
def get_mock_weather(city: str) -> str:
    """返回指定城市的模拟天气，数据非实时。"""
    return f"模拟数据：{city} 晴，25°C；不是实时天气。"

model = ChatOpenAI(
    model="qwen3.8-flash",
    base_url="https://cn-beijing.maas.qianwenaiapi.com/compatible-mode/v1",
    api_key=os.environ["DASHSCOPE_API_KEY"],

)
tools = [get_mock_weather]
model_with_tools = model.bind_tools(tools)

def chatbot(state: State):
    return {"messages": [model_with_tools.invoke(state["messages"])]}

tools_by_name = {t.name: t for t in tools}

def run_tools(state: State):
    last_message = state["messages"][-1]
    outputs = []
    for call in last_message.tool_calls:
        result = tools_by_name[call["name"]].invoke(call["args"])
        outputs.append(ToolMessage(content=str(result), name=call["name"], tool_call_id=call["id"]))
    return {"messages": outputs}

def route_tools(state: State):
    return "tools" if state["messages"][-1].tool_calls else END

graph = StateGraph(State)
graph.add_node("chatbot", chatbot)
graph.add_node("tools", run_tools)
graph.add_edge(START, "chatbot")
graph.add_conditional_edges("chatbot", route_tools)
graph.add_edge("tools", "chatbot")
app = graph.compile()

if __name__ == "__main__":
    result = app.invoke({"messages": [HumanMessage(content="上海天气怎么样？")]})
    for message in result["messages"]:
        print(message.type, message.content)
        if getattr(message, "tool_calls", None):
            print("tool_calls:", message.tool_calls)
