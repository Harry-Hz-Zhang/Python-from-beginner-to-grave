# 第四章：智能体核心抽象与内置角色剖析 (AgentBase & Built-ins)

## 1. 章节导读

在 AgentScope 框架中，所有能够感知环境、接收消息并做出决策的实体，都是由基类 **`AgentBase`** 衍生而来的。

AgentScope 的智能体设计遵循 Actor 模型的理念：
- **自治实体**：每个 Agent 封装自身的内部状态（记忆、所绑定的模型、工具集、配置参数）。
- **消息驱动**：通过 `reply()` 接收输入消息并生成应答，通过 `observe()` 单向倾听外部广播而不做应答。
- **一致协议**：对外统一支持函数式异步调用 `await agent(msg)`。

---

## 2. AgentBase 生命周期与核心机制

```mermaid
sequenceDiagram
    autonumber
    actor Caller as 外部调用者 / Pipeline
    participant Agent as AgentBase 实例
    participant Mem as 内部记忆 (Memory)
    participant Hook as 钩子与中间件 (Hooks)

    Note over Caller, Agent: 消息驱动交互开始
    Caller->>Agent: await agent(input_msg)
    Agent->>Hook: 执行 Pre-reply Hooks (鉴权/格式化)
    Agent->>Mem: 记录输入消息 (input_msg)
    Agent->>Agent: 执行 reply() 核心业务逻辑 (推理/调用工具)
    Agent->>Mem: 记录自身输出消息 (response_msg)
    Agent->>Hook: 执行 Post-reply Hooks (审计/Token计费)
    Agent-->>Caller: 返回 response_msg (Msg 对象)
    
    Note over Caller, Agent: 单向观察广播 (不生成回复)
    Caller->>Agent: await agent.observe(broadcast_msg)
    Agent->>Mem: 存入记忆库，保持全局上下文同步
```

### 核心方法契约：
1. **`async def reply(self, msg: Optional[Msg] = None) -> Msg`**：核心决策入口。当智能体被要求发言时触发，必须返回一个 `Msg` 实例。
2. **`async def observe(self, msg: Optional[Union[Msg, list[Msg]]] = None) -> None`**：仅吸收并记忆上游广播的消息，不产生回复。
3. **`UserAgent`**：专职代表人机交互的角色，既可以通过终端控制台交互接收人类指令，也可以通过 `override_instance_input_method` 对接 Web 前端输入队列或自动化测试桩。

---

## 3. 本章代码清单

| 脚本文件 | 演示重点 |
| :--- | :--- |
| [`01_custom_agent_base.py`](01_custom_agent_base.py) | 演示继承 `AgentBase` 规范，实现包含状态记录与个性化回复的自定义领域 Agent |
| [`02_user_agent_interaction.py`](02_user_agent_interaction.py) | 演示 `UserAgent` 交互机制与自定义输入拦截（适用于自动化测试与 Web UI 注入） |
| [`03_guardrail_rule_agent.py`](03_guardrail_rule_agent.py) | 演示构建安全防火墙拦截 Agent（敏感词阻断、长度熔断与合规打标） |
