import json
from order_assistant import lookup_order
# 1. 查看对象类型（确认它已从 function 变成 StructuredTool）
print("对象类型:", type(lookup_order))

# 2. 查看工具基础信息
print("工具名称 (.name):", lookup_order.name)
print("工具描述 (.description):", lookup_order.description)

# 3. 查看完整的参数 Schema（包含所有参数）
print("完整参数模型 (.args_schema):", lookup_order.args_schema)

# 4. 查看真正暴露给大模型（LLM）的参数 Schema（会发现 InjectedToolCallId 已被自动隐藏！）
llm_schema = lookup_order.get_input_schema().model_json_schema()
print("暴露给 LLM 的 JSON Schema:\n", json.dumps(llm_schema, indent=2, ensure_ascii=False))

a = [1,2]
print( 1 in a)