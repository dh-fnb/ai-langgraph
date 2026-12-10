# LangGraph Python 学习与实操

从一张工单图开始，练习如何定义状态、调用工具、保存检查点和恢复人工审批。最后把订单助手与退款专员接入本地开发服务器，通过 HTTP 操作同一个会话。[LangGraph 中文文档](https://langgraph.com.cn/)

## 环境与运行

练习使用 Python 3.13 和 LangGraph 1.2.24 验证。当前工作区已有 `.venv`。在新环境中可以从项目目录执行以下命令重新安装。

```powershell
python -m venv .venv
python -m pip --python .venv install -r .\requirements.txt
```

在 PowerShell 中，用下面的命令运行第一课。换成索引里的脚本名即可运行其他练习。

```powershell
.\.venv\Scripts\python.exe -X utf8 .\ticket_workflow.py
```

## 练习索引

| 练习 | 运行时观察点 | 阅读 |
| --- | --- | --- |
| [工单分流](ticket_workflow.py) | 节点返回局部更新，`history` 追加记录。退款分支暂停等待审批 | [图的概述](https://langgraph.com.cn/concepts/low_level.1.html) · [添加人工干预](https://langgraph.com.cn/tutorials/get-started/4-human-in-the-loop/index.html) |
| [订单助手](order_assistant.py) | `ToolNode` 执行查询，工具把订单号写入 `last_order_id`。同一线程可以说“再查一次” | [添加工具](https://langgraph.com.cn/tutorials/get-started/2-add-tools/index.html) · [添加记忆](https://langgraph.com.cn/tutorials/get-started/3-add-memory/index.html) · [自定义状态](https://langgraph.com.cn/tutorials/get-started/5-customize-state/index.html) |
| [检查点回溯](checkpoint_lab.py) | 在工具执行前重放 A100，再从早期检查点改为查询 A200。按原检查点 ID 仍可读回 A100 | [时间旅行](https://langgraph.com.cn/tutorials/get-started/6-time-travel/index.html) |
| [跨进程恢复](durable_ticket.py) | 让一个进程暂停，另一个进程用同一个 SQLite 文件和线程 ID 提交审批 | [持久化](https://langgraph.com.cn/concepts/persistence.1.html) |
| [并行运费计算](shipping_workflow.py) | 每个包裹生成一个 `Send`，各子图独立计算，父图汇总一次，合计 38 元 | [图的概述](https://langgraph.com.cn/concepts/low_level.1.html) · [子图](https://langgraph.com.cn/concepts/subgraphs.1.html) |
| [重试与失败恢复](retry_lab.py) | 运费查询耗尽重试后恢复。地址校验的结果标记为 `cached: True`，校验函数只执行一次 | [待处理写入](https://langgraph.com.cn/concepts/persistence.1.html) · [重试策略](https://docs.langchain.com/oss/python/langgraph/fault-tolerance#retries) |
| [函数式工单](functional_ticket.py) | 审批恢复时入口函数再次执行，分类任务返回已保存的结果 | [函数式 API](https://langgraph.com.cn/concepts/functional_api.1.html) |
| [跨会话记忆](memory_lab.py) | 同一个用户的新会话从第 1 轮开始，仍可读到配送偏好。另一个用户的偏好独立 | [记忆存储](https://langgraph.com.cn/concepts/persistence.1.html) |
| [客服交接](support_handoff.py) | 订单助手转交退款专员。父图检查点的 `next` 变为 `refunds`，工具调用和回执使用同一个 ID | [多智能体](https://langgraph.com.cn/concepts/multi_agent.1.html) |
| [本地 API 客户端](support_client.py) | 创建线程，查物流，提交退款，读取暂停状态，最后通过 HTTP 提交审批 | [部署](https://langgraph.com.cn/tutorials/deployment/index.html) · [运行本地服务器](https://docs.langchain.com/oss/python/langgraph/local-server) |

订单助手默认使用固定规则和本地示例数据。配置好 `OPENAI_API_KEY` 后，可用 `--model gpt-4.1` 或账号中其他支持工具调用的模型运行同一张图。模型模式的工具协议已用模拟 HTTP 响应验证，云端调用需要可用的模型凭据。[聊天模型工具调用](https://langgraph.com.cn/tutorials/get-started/2-add-tools/index.html)

## 在不同进程里审批退款

每条命令都启动一个独立的 Python 进程。默认检查点文件是当前目录下的 `ticket_checkpoints.sqlite`，也可以在子命令前用 `--db` 指定路径。两次检查的预期结果分别是待执行 `review_refund` 和终态 `approved`。

```powershell
$ticket = [guid]::NewGuid().ToString()
.\.venv\Scripts\python.exe -X utf8 .\durable_ticket.py start $ticket "我想申请退款"
.\.venv\Scripts\python.exe -X utf8 .\durable_ticket.py inspect $ticket
.\.venv\Scripts\python.exe -X utf8 .\durable_ticket.py resume $ticket approve
.\.venv\Scripts\python.exe -X utf8 .\durable_ticket.py inspect $ticket
```

## 用本地 API 完成客服交接

`langgraph.json` 把客服图注册为 `support`。服务端负责保存线程和检查点。当前工作区已安装 CLI，新环境可以执行 `python -m pip --python .venv install 'langgraph-cli[inmem]==0.4.44'`。在 Windows 下使用 UTF-8，并关闭彩色日志。[应用结构](https://docs.langchain.com/oss/python/langgraph/application-structure) · [CLI 开发模式](https://docs.langchain.com/langsmith/cli#dev)

```powershell
$env:PYTHONUTF8 = '1'
$env:LOG_COLOR = 'false'
$env:LANGSMITH_TRACING = 'false'
.\.venv\Scripts\langgraph.exe dev --host 127.0.0.1 --port 2024 --no-browser --no-reload
```

服务器启动后，在另一个 PowerShell 窗口进入同一目录。下列客户端命令分别创建独立的线程，预期得到 `approved` 和 `rejected`。完成后在服务器窗口按 Ctrl+C 停止服务。

```powershell
.\.venv\Scripts\python.exe -X utf8 .\support_client.py
.\.venv\Scripts\python.exe -X utf8 .\support_client.py --reject
```

## 自测

1. 在并行运费练习中，将偏远包裹改为普通地区。先预测哪条 `quote_parcel` 更新会变化，再运行确认总价为 33 元。
2. 在检查点练习中，尝试从最终检查点重放。对照它的 `next`，解释为什么没有节点更新。
3. 在跨会话记忆练习中，将 Alice 的偏好更新为 `courier`，再用她的另一个线程查询。说明为什么配送偏好会更新，而轮数仍按线程累加。
4. 在本地 API 练习中执行拒绝路径。对照审批前的 `next` 和审批后的 `refund_status`，解释为什么提交结果时要沿用同一个线程 ID。
