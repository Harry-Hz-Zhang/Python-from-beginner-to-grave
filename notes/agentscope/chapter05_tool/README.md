# 第五章：现代工具系统、MCP 与技能生态 (Toolkit, Builtins, MCP & Skills)

## 1. 现代工具体系架构：`Toolkit` & `ToolBase`

### 1.1 彻底取代 1.x `ServiceToolkit`
在 1.x 中，`ServiceToolkit` 返回简单的 `ServiceResponse(status=..., content=...)`，缺乏流式分块（Chunks）、缺乏参数强类型校验、无法与系统沙箱联动。
在 2.0 中：
* `ToolBase`：所有工具的强抽象基类。
* `ParamsBase`：依托 Pydantic BaseModel 自动生成 LLM Function Calling 的精确 JSON Schema。
* `FunctionTool`：普通 Python 函数即刻适配为标准工具。
* `ToolGroup`：工具分组与动态启闭授权。
* **`Toolkit.add_tool()` 异步设计**：注意 `add_tool` 为 `async` 方法，因为 2.0 原生支持动态挂载外部 MCP Server，工具注册过程可能触发异步网络握手与远程工具清单动态抓取。

---

## 2. 开箱即用内置系统工具集 (`agentscope.tool`)

1. **终端与代码执行**：
   - `Bash` / `PowerShell`：跨平台终端命令执行，内置危险指令黑白名单过滤。
   - `Read` / `Write` / `Edit`：精准智能文件编辑（支持局部正则替换与差分应用）。
   - `Glob` / `Grep`：大规模项目树检索与模式搜索。
2. **任务与规划工具**：
   - `TaskCreate` / `TaskUpdate` / `TaskGet` / `TaskList`：智能体自主管理 TODO 任务清单。

---

## 3. MCP (Model Context Protocol) 深度集成

Anthropic 推出的开放协议 MCP 已经成为智能体外设连接的事实标准。AgentScope 2.0 提供原生深度集成：
* `MCPClient`：统一适配 stdio 管道与远程 SSE/HTTP 端点。
* `MCPTool`：将外部 MCP Server 提供的工具无缝注册为 `Toolkit` 中的本地可执行工具。
* 支持 Docker 环境下的 MCP Header 运行时透传与连接断线重连。

---

## 4. 章节实战代码导读

见 `05_toolkit_mcp_lab.py`：
1. **自定义 Pydantic 工具开发**：编写数据库查询工具。
2. **Python 函数转工具 (`FunctionTool`)**：零门槛将业务逻辑封装为 Agent 工具。
3. **自主任务规划工具集联动**：通过 Task 增删改查实现多步骤长任务跟踪。
