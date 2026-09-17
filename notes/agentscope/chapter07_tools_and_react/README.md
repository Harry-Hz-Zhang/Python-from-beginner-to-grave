# 第七章：工具生态与服务套件 (ServiceToolkit & Tool Calling)

## 1. 章节导读

大型语言模型本身是一个封闭的计算系统，无法直接感知外部世界的实时动态，也无法直接执行具有副作用（Side Effect）的系统操作（如执行代码、查询 SQL 数据库、发送邮件）。

AgentScope 提供了统一的工具抽象层：
- **`Toolkit`**：负责纳管所有工具函数的注册表。
- **自动 Schema 解析**：开发者只需编写普通的带有 Type Hints 与标准 Docstring 的 Python 函数，`Toolkit.register_tool_function()` 会自动将其转换为符合 OpenAI / DashScope Function Calling 规范的 JSON Schema。
- **`ToolResponse` 与流式执行**：统一工具调用的输入输出协议，支持执行过程的流式返回与异常捕获。
- **`ReActAgent`**：内置实现标准的 ReAct（Reasoning and Acting）推理引擎，自动循环执行：思考 (Thought) -> 决定调工具 (ToolUse) -> 执行工具 (ToolResult) -> 产出最终答案 (Final Answer)。

---

## 2. 工具调用与 ReAct 推理闭环架构

```mermaid
sequenceDiagram
    autonumber
    actor User as 用户提问
    participant ReAct as ReActAgent
    participant LLM as 大语言模型 (ChatModel)
    participant TK as Toolkit 工具箱
    participant Func as 本地 Python 工具函数

    User->>ReAct: await react_agent(user_msg)
    ReAct->>TK: 获取当前挂载的所有工具 JSON Schemas
    ReAct->>LLM: 发送 Prompt + Tools 描述
    LLM-->>ReAct: 返回 ToolUseBlock(name='calculate_bmi', input={...})
    
    ReAct->>TK: await tk.call_tool_function(tool_use_block)
    TK->>Func: 映射调用本地实际 Python 函数
    Func-->>TK: 返回 ToolResponse(content=...)
    TK-->>ReAct: 反哺 ToolResultBlock 给 Agent 记忆

    ReAct->>LLM: 再次请求大模型：附带工具调用结果
    LLM-->>ReAct: 产生最终结论 TextBlock("您的 BMI 是 22.86...")
    ReAct-->>User: 交付最终回复
```

---

## 3. 本章代码清单

| 脚本文件 | 演示重点 |
| :--- | :--- |
| [`01_custom_tools_schema.py`](01_custom_tools_schema.py) | 演示编写带规范 Docstring 的 Python 工具函数、使用 `Toolkit` 自动解析 JSON Schema 与调用 |
| [`02_builtin_python_executor.py`](02_builtin_python_executor.py) | 演示使用 AgentScope 内置的 `execute_python_code` 独立子进程安全执行动态计算脚本 |
| [`03_react_reasoning_loop.py`](03_react_reasoning_loop.py) | 演示 `ReActAgent` 装配 `Toolkit` 实现“思考-调用工具-反哺结果-总结输出”的完整端到端推理闭环 |
