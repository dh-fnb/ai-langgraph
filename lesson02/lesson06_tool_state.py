from typing import Annotated, TypedDict
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command, interrupt

class State(TypedDict):
    messages: Annotated[list, add_messages]
    name: str
    birthday: str

@tool
def human_assistance(name: str, birthday: str, tool_call_id: Annotated[str, InjectedToolCallId]):
    """Review fictional information."""
    reviewed = interrupt({"name": name, "birthday": birthday})
    verified_name = reviewed.get("name", name)
    verified_birthday = reviewed.get("birthday", birthday)
    message = ToolMessage("人工核对完成", tool_call_id=tool_call_id)
    return Command(update={"name": verified_name, "birthday": verified_birthday, "messages": [message]})
builder = StateGraph(State)
builder.add_node("tools", ToolNode([human_assistance]))
builder.add_edge(START, "tools")
builder.add_edge("tools", END)
app = builder.compile(checkpointer=MemorySaver())

config = {"configurable": {"thread_id": "review-demo"}}
fake_call = AIMessage(content="", tool_calls=[{"name": "human_assistance", "args": {"name": "虚构甲", "birthday": "2000-01-01"}, "id": "review-1", "type": "tool_call"}])
app.invoke({"messages": [fake_call], "name": "未核对", "birthday": "未核对"}, config)
print("暂停:", app.get_state(config).tasks[0].interrupts)
print("暂停时 name/birthday:", app.get_state(config).values["name"], app.get_state(config).values["birthday"])
print("next:", app.get_state(config).next)
name = input("输入核对后的虚构姓名: ")
result = app.invoke(Command(resume={"name": name, "birthday": "2001-02-03"}), config)
print("恢复后 name/birthday:", result["name"], result["birthday"])
for msg in result["messages"]:
    print(msg.type, msg.content, getattr(msg, "tool_call_id", ""))
print("恢复后 next:", app.get_state(config).next)
app.update_state(config, {"birthday": "2002-03-04"})
print(app.get_state(config).values)
for s in app.get_state_history(config):
    print(s.values.get("birthday"), s.next)