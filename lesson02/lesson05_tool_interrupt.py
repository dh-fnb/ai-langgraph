from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, END, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Command, interrupt

@tool
def human_assistance(query: str) -> str:
    "Request assistance from a human."
    response = interrupt({"query": query})
    return response["data"]
builder = StateGraph(MessagesState)
builder.add_node("tools", ToolNode([human_assistance]))
builder.add_edge(START, "tools")
builder.add_edge("tools", END)
app = builder.compile(checkpointer=MemorySaver())

config = {"configurable": {"thread_id": "tool-demo"}}
call = dict(name="human_assistance", args={"query": "请给一条建议"}, id="demo-1", type="tool_call")
fake_call = AIMessage(content="", tool_calls=[call])
paused = app.invoke({"messages": [fake_call]}, config)
print("中断信息:", paused.get("__interrupt__"))
print("暂停时 next:", app.get_state(config).next)
answer = input("人工回复: ")
resumed = app.invoke(Command(resume={"data": answer}), config)
for message in resumed["messages"]:
    print(message.type, message.content, getattr(message, "tool_call_id", ""))
print("恢复后 next:", app.get_state(config).next)