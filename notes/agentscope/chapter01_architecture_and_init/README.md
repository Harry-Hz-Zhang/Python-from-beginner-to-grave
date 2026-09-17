# 第一章：AgentScope 架构认知与环境初始化

## 1. 章节导读

AgentScope 是阿里巴巴开源的新一代多智能体（Multi-Agent）开发框架，其核心设计目标是**降低多智能体系统的工程化门槛，提供简单直观、纯 Pythonic、高容错、可扩展的开发体验**。

在传统的 Agent 框架中，开发者往往需要受限于特定的有向无环图（DAG）语法或复杂的外部状态编排配置文件。AgentScope 提出了一种更符合 Python 开发者心智的编程范式：**以原生 Python 控制流（`for`、`while`、`if`）为主干，以消息传递（Message-Passing）为血脉，以 Actor 模型为基础**。

---

## 2. 核心架构三层模型

```mermaid
graph TD
    subgraph UI & Tracing ["可观测与交互层"]
        Studio["AgentScope Studio (as_studio)"]
        Trace["链路追踪 (Tracing)"]
        Replay["会话复盘 (Replay)"]
    end

    subgraph Runtime ["分布式运行时层"]
        A2A["A2A 智能体协议"]
        Session["多租户会话 (JSON/Redis Session)"]
        Dist["RPC 跨机协同"]
    end

    subgraph Core ["核心框架层"]
        Agent["Agent 抽象 (AgentBase / ReActAgent)"]
        Msg["消息体系 (Msg / Blocks)"]
        Pipe["编排中枢 (MsgHub / Pipeline)"]
        Model["模型适配 (ModelWrapper)"]
        Tool["服务生态 (Toolkit)"]
        Mem["记忆系统 (Memory)"]
    end

    UI & Tracing --> Runtime
    Runtime --> Core
```

1. **核心框架层 (Core Layer)**：
   - `AgentBase`：定义智能体的核心生命周期与响应契约（`reply`, `observe`, `speak`）。
   - `Msg` 与 `ContentBlock`：承载多模态数据、文本、思考过程与工具调用的消息载体。
   - `MsgHub` 与 `Pipeline`：提供群聊自动广播中枢与声明式工作流管道。
   - `ModelWrapper`：统一适配国内外不同 LLM 提供商。
   - `Toolkit`：工具函数自动解析与执行。
   - `Memory`：提供短期会话与长期记忆管理。
2. **运行时层 (Runtime Layer)**：
   - 提供 Agent-to-Agent (A2A) 互通标准与多租户会话持久化能力。
3. **可观测与工具层 (Studio & Tracing Layer)**：
   - 实时推送 LLM 调用的 Trace、Prompt、Token 消耗统计与可视化回放。

---

## 3. 全局初始化：`agentscope.init()`

任何 AgentScope 程序在启动时，推荐首先调用 `agentscope.init()` 完成全局上下文的构建：

```python
import agentscope

agentscope.init(
    project="AgentLearning",       # 项目标识
    name="QuickStartDemo",        # 当前运行实例名称
    logging_level="INFO",         # 日志级别
    save_dir="./runs",            # 日志与中间数据持久化目录
    save_log=True,                # 是否保存日志文件
    save_api_invoke=True,         # 是否记录模型 API 的完整输入与响应
    studio_url=None,              # 可选：连接 AgentScope Studio Web 监控
)
```

---

## 4. 本章代码清单

| 脚本文件 | 演示重点 |
| :--- | :--- |
| [`01_quickstart_init.py`](01_quickstart_init.py) | 演示 `agentscope.init()` 的规范用法、日志输出控制与运行目录生成 |
| [`02_inspect_modules.py`](02_inspect_modules.py) | 动态自省 AgentScope 1.0 的顶层命名空间与核心组件，核验运行环境 |
