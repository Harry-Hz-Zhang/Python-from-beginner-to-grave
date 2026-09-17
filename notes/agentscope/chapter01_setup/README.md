# 第一章：AgentScope 2.0 架构演变、设计哲学与极速起步

## 1. 架构演进与设计哲学

AgentScope 2.0 是阿里巴巴团队针对现代大模型前沿推理能力与工业生产级部署需求彻底重构的新一代多智能体框架。

### 1.1 核心设计哲学：Trust the Model, Not the Orchestration
* **从“僵化编排”转向“以模型为中心”**：在早期 1.x 时代，开发者倾向于用详尽硬编码的状态图与 Prompt 模版束缚大模型。而在 2.0 时代，大模型具备极强的主动推理（ReAct）、多步工具调用（Tool Use）和自我反思能力。框架的核心定位是：**为大模型提供最干净的运行时环境、最坚固的安全隔离防护网以及通用的生态外设协议**。
* **彻底去单例化（No Global Singleton）**：废弃了 1.x 的 `agentscope.init(...)` 全局单例函数。在 2.0 中，所有组件（`Agent`、`ChatModelBase`、`Toolkit`、`Workspace`）均为独立显式实例，从物理上消除了多租户并发和微服务化时的变量污染。

### 1.2 系统架构分层全景图

```
+-----------------------------------------------------------------------+
|                       Agent Service (FastAPI)                         |
|   Multi-Tenancy  |  Session Store  |  Background Tasks  |  Web UI/IM  |
+-----------------------------------------------------------------------+
                                  |
+-----------------------------------------------------------------------+
|                 Orchestration: Agent Team / GoalPipeline              |
|        Leader-Worker Topology  |  SubAgentTemplate  |  SOPEngine      |
+-----------------------------------------------------------------------+
                                  |
+-----------------------------------------------------------------------+
|                     Middleware Onion Interceptors                     |
|    Budget Control  |  Tracing (OTel)  |  Agentic Memory  |  RAG       |
+-----------------------------------------------------------------------+
                                  |
+-----------------------------------------------------------------------+
|                    Core Agent & Event Bus Layer                       |
|   Agent (ReAct)  |  Msg (Blocks)  |  Typed Event Stream (Delta Chunks)|
+-----------------------------------------------------------------------+
                                  |
+-----------------------------------------------------------------------+
|                   Execution, Security & Sandboxes                     |
|  PermissionEngine (5 Modes)  |  Workspace (Local/Docker/E2B/K8s)     |
|  Toolkit & Built-ins         |  MCP Client & Skills                  |
+-----------------------------------------------------------------------+
```

---

## 2. 核心类与 API 变迁对比

| 模块类别 | AgentScope 1.x (已淘汰) | AgentScope 2.0 (当前标准) | 升级理由 |
| :--- | :--- | :--- | :--- |
| **全局初始化** | `agentscope.init(model_configs=...)` | 显式实例化 `Agent(...)` | 支持高并发多租户，彻底消除单例冲突 |
| **模型接入** | `ModelWrapper` 字典配置 | `ChatModelBase` + `Credential` | 强类型注解、原生支持 Thinking 标签与 Prompt Cache |
| **工具箱** | `ServiceToolkit` + `ServiceResponse` | `Toolkit` + `ToolBase` + Pydantic | 原生流式返回 (`ToolChunk`)、MCP 协议与沙箱隔离 |
| **消息模型** | 纯文本/字典字段 `Msg` | 块化消息 (`ContentBlock`: Text, Thinking, ToolCall, etc.) | 完美匹配主流大模型复杂多模态与工具调用流 |
| **终端调试** | 简易控制台打印 | `launch_console(agent)` | 开箱即用支持打字机流式输出、工具折叠与优雅中断 |

---

## 3. 快速起步代码导读

见 `01_quickstart_v2.py`：
1. **环境检测**：校验 Python >= 3.11 及 agentscope >= 2.0.0。
2. **显式构建**：无单例直接装配 Model、Toolkit 与 Agent。
3. **数据流追踪**：全链路呈现“输入字符串 -> Msg -> 模型推理 -> 块化解析 -> 结果输出”的完整数据演变。
