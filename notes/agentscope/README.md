# AgentScope 2.0 官方文档知识体系与工程实战全景指南

> 本目录完全依照 **AgentScope 2.0.8 官方中文文档**（基准入口：[https://docs.agentscope.io/versions/2.0.8/zh/quickstart](https://docs.agentscope.io/versions/2.0.8/zh/quickstart)）的组织结构与演进逻辑进行梳理、重构与归档。
> 涵盖 **4 大核心板块、56 篇官方技术文档与完整代码范式**，旨在为 Python 智能体工程开发提供权威、系统、纯正的架构蓝图与落地指南。

---

## 核心架构哲学：Trust the Model, Not the Orchestration

AgentScope 2.0 代表了面向生产级智能体（Production-Ready Agent）的全新范式转移，其核心支柱包括：
1. **统一模型与凭证抽象**：开箱即用支持主流大模型提供商（DashScope、OpenAI、Anthropic、Gemini、Ollama 等），消除全局单例污染。
2. **块化消息与类型化事件**：基于 `ContentBlock`（文本、思考链、工具调用、二进制多模态）与 `AgentEvent` 流，支撑全双工前后端交互与流式渲染。
3. **三层安全防护体系**：细粒度权限规则（Permission Rules）+ 人机介入确认（Human-In-The-Loop）+ 安全隔离沙箱（Local / Docker / Bubblewrap / E2B Workspace）。
4. **可插拔洋葱中间件**：以 AOP 切面拦截智能体生命周期，原生赋能 Token 预算治理、链路追踪、长期跨会话记忆与 RAG 检索。
5. **智能体即服务 (AaaS)**：原生 FastAPI 部署架构、动态多智能体团队（Leader-Worker）、多租户环境隔离与多 IM 渠道（钉钉、飞书、Discord）。

---

## 官方文档全景导航目录 (Table of Contents)

### 第一部分：快速开始 (01_quickstart)
| 章节 | 文档名称 | 核心主题与说明 | 相对路径 |
| :--- | :--- | :--- | :--- |
| 01 | **AgentScope 2.0 是什么？** | 安全、高效、灵活、完备的大模型多智能体框架全景概览 | [01_what_is_agentscope.md](01_quickstart/01_what_is_agentscope.md) |
| 02 | **快速开始** | 环境安装、依赖配置、编写并运行第一个智能体（含流式输出） | [02_quickstart.md](01_quickstart/02_quickstart.md) |
| 03 | **更新日志** | 2.0 系列版本演进、重要修复与核心功能变更履历 | [03_release_notes.md](01_quickstart/03_release_notes.md) |

---

### 第二部分：核心模块 (02_building_blocks)

#### 1. 基础通信与智能体抽象
- ✉️ **[消息与事件](02_building_blocks/01_message_and_event.md)**：智能体间通信与上下文持久化的基本单元 `Msg`、4 种内容块与 12 种流式 `EventType`
- 🤖 **智能体模块 (Agent)**：
  - [01. 智能体概述](02_building_blocks/02_agent/01_overview.md)：无状态的推理-行动循环引擎核心抽象与生命周期
  - [02. 配置智能体](02_building_blocks/02_agent/02_configure_agent.md)：装配模型、工具集、提示词与运行配置
  - [03. 运行智能体](02_building_blocks/02_agent/03_run_agent.md)：`reply` 同步调用与 `reply_stream` 事件流式分发
  - [04. 中断智能体](02_building_blocks/02_agent/04_interrupt_agent.md)：安全优雅地停止运行中/暂停中的智能体，保障状态一致性
  - [05. 人机交互 (HITL)](02_building_blocks/02_agent/05_human_in_the_loop.md)：危险操作拦截、用户确认挂起与事件驱动恢复

#### 2. 模型与凭据管理 (Model)
- [01. 模型概述](02_building_blocks/03_model/01_overview.md)：凭据接入与模型卡片（Model Card）动态发现机制
- [02. 大语言模型 (LLM)](02_building_blocks/03_model/02_llm.md)：主流提供商对话模型接入、结构化输出与自定义 API 扩展
- [03. 语音合成 (TTS)](02_building_blocks/03_model/03_tts.md)：文本转语音合成、标准模式与流式实时语音合成
- [04. 嵌入模型 (Embedding)](02_building_blocks/03_model/04_embedding.md)：文本与多媒体向量化转换，支撑语义检索与长期记忆

#### 3. 上下文自适应治理 (Context)
- [01. 上下文管理概述](02_building_blocks/04_context/01_overview.md)：智能体工作记忆边界治理与长任务稳定性保障
- [02. 感知环境](02_building_blocks/04_context/02_environment_awareness.md)：动态感知时间、任务执行进度、Token 预算与工具报错
- [03. 压缩上下文](02_building_blocks/04_context/03_compress_context.md)：滑动窗口、摘要压缩与上下文截断策略
- [04. 卸载上下文](02_building_blocks/04_context/04_offload_context.md)：将超出窗口的历史内容持久化到磁盘，支持智能体自主回查

#### 4. 工具、技能与 MCP 生态 (Tool)
- [01. 工具概述](02_building_blocks/05_tool/01_overview.md)：`Toolkit` 工具箱核心抽象、生命周期与元数据协议
- [02. Python 函数工具](02_building_blocks/05_tool/02_python_tool.md)：基于函数或类封装工具、参数校验与同步/异步执行
- [03. MCP 集成](02_building_blocks/05_tool/03_mcp.md)：Model Context Protocol 客户端接入、远程工具调用与沙箱桥接
- [04. Skill 技能扩展](02_building_blocks/05_tool/04_skill.md)：基于 Markdown 规范化指令集（`SKILL.md`）动态拓宽智能体专业技能
- [05. 元工具管理](02_building_blocks/05_tool/05_manage_tools.md)：智能体在运行时根据上下文自主激活/停用工具组

#### 5. 编排、切面与安全体系
- 📋 **[计划模式 (Plan)](02_building_blocks/06_plan.md)**：结构化任务清单（Todo List），协调、追踪与推进复杂多步长任务
- 🧅 **[中间件 (Middleware)](02_building_blocks/07_middleware.md)**：洋葱模型切面机制，无侵入拦截智能体生命周期（预算、审计、注入）
- 🔄 **流水线编排 (Pipeline)**：
  - [01. 流水线概述](02_building_blocks/08_pipeline/01_overview.md)：固化控制流与多智能体协作管道抽象
  - [02. 目标流水线 (Goal)](02_building_blocks/08_pipeline/02_goal_pipeline.md)：执行者-评审者（Actor-Critic）闭环，验证合格后方可交付
- 🛡️ **权限安全系统 (Permission System)**：
  - [01. 权限系统概述](02_building_blocks/09_permission_system/01_overview.md)：三层安全防线协同决策机制
  - [02. 权限模式](02_building_blocks/09_permission_system/02_permission_mode.md)：根据部署场景选择宽松、受控或严格模式
  - [03. 权限规则](02_building_blocks/09_permission_system/03_permission_rule.md)：细粒度允许（Allow）、拒绝（Deny）与询问（Ask）规则
  - [04. 工具内置检查](02_building_blocks/09_permission_system/04_tool_check.md)：工具针对输入参数的静态安全扫描与敏感操作规避
- 📦 **工作区环境隔离 (Workspace)**：
  - [01. 工作区概述](02_building_blocks/10_workspace/01_overview.md)：为智能体提供独立文件系统与代码执行隔离空间
  - [02. 运行工作区](02_building_blocks/10_workspace/02_run_workspace.md)：本地、Docker 沙箱与轻量容器化工作区启动与连接
  - [03. 管理资源](02_building_blocks/10_workspace/03_manage_resources.md)：在沙箱运行时动态添加/移除 MCP 服务与本地技能
  - [04. MCP 网关](02_building_blocks/10_workspace/04_mcp_gateway.md)：沙箱内隔离 MCP 服务向宿主机的受控暴露机制

#### 6. 高级智能体形态与协议
- 📚 **[RAG 知识检索增强](02_building_blocks/11_rag.md)**：知识库构建、文档切片分块、向量相似度检索与上下文召回
- 🧠 **[长期记忆 (Long-Term Memory)](02_building_blocks/12_long_term_memory.md)**：跨会话、跨任务的持久化事实与经验记忆中间件
- 💻 **[终端 UI (Console)](02_building_blocks/13_console.md)**：基于 Rich 的彩色终端交互界面，便捷进行本地调试与链路分析
- 🎙️ **实时语音智能体 (Realtime)**：
  - [01. 实时语音概述](02_building_blocks/14_realtime/01_overview.md)：全双工语音交互架构与多模态流式通信
  - [02. 语音到语音 (Speech-to-Speech)](02_building_blocks/14_realtime/02_speech_to_speech.md)：端到端多模态语音大模型实时对话与边说边调用工具
- 🌐 **[A2A 跨智能体协议](02_building_blocks/15_a2a.md)**：Agent-to-Agent 通信协议，标准化跨进程、跨网络智能体互通

---

### 第三部分：智能体即服务 (03_agent_as_a_service)

| 章节 | 文档名称 | 核心主题与说明 | 相对路径 |
| :--- | :--- | :--- | :--- |
| 01 | **生产服务架构** | 基于 FastAPI 的多租户、多会话并发 Agent HTTP 服务底座 | [01_architecture.md](03_agent_as_a_service/01_architecture.md) |
| 02 | **智能体团队** | Leader 智能体通过内置 Team 工具自主派生并调度 Worker 智能体 | [02_agent_team.md](03_agent_as_a_service/02_agent_team.md) |
| 03 | **资源共享** | 组织与团队级别安全共享 API 凭证、智能体模板与知识库资产 | [03_sharing.md](03_agent_as_a_service/03_sharing.md) |
| 04 | **分布式 RAG 服务** | 一键启动的多租户、高可用独立知识库检索与切片索引微服务 | [04_rag_service.md](03_agent_as_a_service/04_rag_service.md) |
| 05 | **工作区管理** | 生产服务中动态分配、回收与监控各会话的执行沙箱环境 | [05_workspace_manager.md](03_agent_as_a_service/05_workspace_manager.md) |
| 06 | **MCP 与技能中心 (Hub)** |  |  |
| - | · [中心概览](03_agent_as_a_service/06_hub/01_overview.md) | 统一接入公网市场与企业私有 MCP / Skill 仓库的注册发现中心 | [06_hub/01_overview.md](03_agent_as_a_service/06_hub/01_overview.md) |
| - | · [MCP 中心](03_agent_as_a_service/06_hub/02_mcp_hub.md) | 用户按需安装第三方 MCP 工具并配置个性化凭证 | [06_hub/02_mcp_hub.md](03_agent_as_a_service/06_hub/02_mcp_hub.md) |
| - | · [技能中心](03_agent_as_a_service/06_hub/03_skill_hub.md) | 共享与一键装配领域专精 Prompt 指令包（Skills） | [06_hub/03_skill_hub.md](03_agent_as_a_service/06_hub/03_skill_hub.md) |
| 07 | **消息渠道集成 (Channel)** |  |  |
| - | · [渠道概览](03_agent_as_a_service/07_channel/01_overview.md) | 将 AgentScope 部署的智能体无缝入驻主流企业即时通讯平台 | [07_channel/01_overview.md](03_agent_as_a_service/07_channel/01_overview.md) |
| - | · [会话路由](03_agent_as_a_service/07_channel/02_routing.md) | 消息到达后的分流策略：多群聊、单聊路由与隔离会话映射 | [07_channel/02_routing.md](03_agent_as_a_service/07_channel/02_routing.md) |
| - | · [飞书渠道对接](03_agent_as_a_service/07_channel/03_feishu.md) | 飞书 Bot 事件订阅、卡片富文本消息渲染与双向会话流 | [07_channel/03_feishu.md](03_agent_as_a_service/07_channel/03_feishu.md) |
| - | · [钉钉渠道对接](03_agent_as_a_service/07_channel/04_dingtalk.md) | 钉钉群机器人 Webhook 与企业内部应用会话互通 | [07_channel/04_dingtalk.md](03_agent_as_a_service/07_channel/04_dingtalk.md) |
| - | · [Discord 渠道对接](03_agent_as_a_service/07_channel/05_discord.md) | 海外 Discord Bot 网关接入与服务器频道事件监听 | [07_channel/05_discord.md](03_agent_as_a_service/07_channel/05_discord.md) |
| - | · [自定义渠道开发](03_agent_as_a_service/07_channel/06_custom.md) | 继承 `ChannelBase` 扩展对接微信、Slack 等任意外部平台 | [07_channel/06_custom.md](03_agent_as_a_service/07_channel/06_custom.md) |

---

### 第四部分：其他与迁移 (04_others)
- ❓ **[常见问题 (FAQ)](04_others/01_faq.md)**：模型配置报错、权限拒批排错、工具沙箱超时与流式通信常见疑问解答
- 🔄 **[版本迁移指南 (1.x -> 2.0)](04_others/02_change_log.md)**：废弃 API 对照表（如 `agentscope.init()`、`msghub`、旧版 ModelWrapper）与平滑迁移指引

---

## 极速体验：最简智能体运行代码

以下代码源自 [快速开始](01_quickstart/02_quickstart.md)，展示了 AgentScope 2.0 中最纯粹、标准化的智能体初始化与流式事件交互方式：

```python
import asyncio
import os

from agentscope.agent import Agent
from agentscope.credential import DashScopeCredential
from agentscope.event import EventType
from agentscope.message import UserMsg
from agentscope.model import DashScopeChatModel
from agentscope.tool import Toolkit, Bash, Read, Write, Edit


async def main() -> None:
    # 1. 组装智能体（纯声明式，无单例全局污染）
    agent = Agent(
        name="Friday",
        system_prompt="You are a helpful assistant named Friday.",
        model=DashScopeChatModel(
            credential=DashScopeCredential(
                api_key=os.getenv("DASHSCOPE_API_KEY"),
            ),
            model="qwen-plus",
        ),
        toolkit=Toolkit(tools=[Bash(), Read(), Write(), Edit()]),
    )

    user_msg = UserMsg(name="user", content="Hello, who are you?")

    # 方式一：等待最终结果（返回完整包含多轮思考与工具执行结果的 AssistantMsg）
    # reply_msg = await agent.reply(user_msg)
    # print(reply_msg.get_text_content())

    # 方式二：类型化事件流（推荐生产环境使用，支持推理思维链与工具调用过程展示）
    async for event in agent.reply_stream(user_msg):
        match event.type:
            case EventType.TEXT_BLOCK_DELTA:
                # 增量文本输出（流式打字机效果）
                print(event.data.get("text", ""), end="", flush=True)
            case EventType.TOOL_CALL_START:
                # 工具调用即将发起
                print(f"\n[Tool Call] {event.data.get('name')}(...)")
            case EventType.TOOL_CALL_OUTPUT:
                # 工具返回结果
                print(f"[Tool Result] {event.data.get('output')}")
            case EventType.MESSAGE_FINISHED:
                print("\n[Finished]")


if __name__ == "__main__":
    asyncio.run(main())
```

---

## 学习建议与阅读路径

1. **第 1 阶段：新手起步 (Day 1)**
   - 精读 [01_what_is_agentscope.md](01_quickstart/01_what_is_agentscope.md) 理解 2.0 范式转变。
   - 跟随 [02_quickstart.md](01_quickstart/02_quickstart.md) 本地运行第一个智能体，理解 `reply` 与 `reply_stream` 的区别。
2. **第 2 阶段：掌握三大基石 (Day 2 - 3)**
   - 深入 [01_message_and_event.md](02_building_blocks/01_message_and_event.md) 理解块化消息协议与事件模型。
   - 阅读 [智能体配置与运行](02_building_blocks/02_agent/01_overview.md) 以及 [模型凭证](02_building_blocks/03_model/01_overview.md)。
   - 学习 [工具与 MCP](02_building_blocks/05_tool/01_overview.md)，掌握如何接入外部工具能力。
3. **第 3 阶段：生产安全与高级编排 (Day 4 - 5)**
   - 阅读 [权限系统](02_building_blocks/09_permission_system/01_overview.md) 与 [工作区沙箱](02_building_blocks/10_workspace/01_overview.md)，构建高安全生产级智能体。
   - 学习 [中间件](02_building_blocks/07_middleware.md) 进行预算管理与链路追踪，配置 [长期记忆](02_building_blocks/12_long_term_memory.md) 与 [RAG](02_building_blocks/11_rag.md)。
4. **第 4 阶段：企业级微服务部署 (Day 6 - 7)**
   - 学习 [01_architecture.md](03_agent_as_a_service/01_architecture.md) 将智能体包装为 HTTP 微服务。
   - 结合 [02_agent_team.md](03_agent_as_a_service/02_agent_team.md) 实现多智能体自主分工协作。
   - 接入 [钉钉](03_agent_as_a_service/07_channel/04_dingtalk.md) 或 [飞书](03_agent_as_a_service/07_channel/03_feishu.md) 完成 IM 落地闭环。
