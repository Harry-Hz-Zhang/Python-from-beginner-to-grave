# 第二章：统一模型抽象层与适配调度 (ModelWrapper)

## 1. 章节导读

在多智能体系统中，不同的智能体可能需要调用不同服务商（如 OpenAI、通义千问 DashScope、Anthropic Claude、Google Gemini 或本地开源 Ollama）的不同大模型。

如果直接使用各个模型官方的原生 SDK，会导致代码中充斥着各类不一致的请求字段、响应解析逻辑与异常体系。AgentScope 1.0 提供了高度抽象的统一模型层：
- **统一输入**：接受经过格式化转译的 `list[dict]` 消息列表。
- **统一输出**：返回结构化的 `ChatResponse`，内含 `TextBlock`（文本）、`ToolUseBlock`（工具调用）、`ThinkingBlock`（深度思考过程）以及 `ChatUsage`（Token 用量）。
- **统一流式**：支持异步迭代器（AsyncGenerator）实现平滑流式吐字。

---

## 2. 核心架构与模型适配矩阵

```mermaid
graph LR
    subgraph MultiAgentMessages ["多智能体 Msg 消息流"]
        M1["Msg(Alice, 'Hello')"]
        M2["Msg(Bob, 'World')"]
    end

    subgraph FormatterLayer ["格式化转译层 (Formatter)"]
        F1["OpenAIMultiAgentFormatter"]
        F2["DashScopeMultiAgentFormatter"]
    end

    subgraph ModelLayer ["统一模型抽象 (ModelWrapper)"]
        OAI["OpenAIChatModel (支持 vLLM/DeepSeek/Ollama)"]
        DS["DashScopeChatModel (通义千问全系列)"]
        ANT["AnthropicChatModel"]
        GEM["GeminiChatModel"]
    end

    MultiAgentMessages --> F1 & F2
    F1 --> OAI
    F2 --> DS
```

### 关键组件说明：
1. **`OpenAIChatModel`**：不仅适用于官方 OpenAI 服务，还可以通过设置 `client_kwargs={"base_url": "..."}` 轻松接入任何兼容 OpenAI 规范的本地或云端推理端点（如 DeepSeek、Moonshot、vLLM、Ollama、OneAPI 等）。
2. **`DashScopeChatModel`**：原生对接阿里云百炼（DashScope），支持 Qwen 旗舰大模型及 `enable_thinking=True` 深度思考模式。
3. **`Formatter`（Prompt 格式化器）**：
   - 核心任务：解决多智能体之间的名字（Name）在标准 OpenAI `system/user/assistant` 角色中无法直接表达的问题。
   - `OpenAIMultiAgentFormatter` 会将非 Assistant 角色智能体的发言以带有标签前缀（如 `name: content`）的形式合并规范化，确保大模型理解发言主体。

---

## 3. 本章代码清单

| 脚本文件 | 演示重点 |
| :--- | :--- |
| [`01_openai_compatible_model.py`](01_openai_compatible_model.py) | 演示 `OpenAIChatModel` 的初始化、环境变量读取、非流式调用与流式打印 |
| [`02_dashscope_model.py`](02_dashscope_model.py) | 演示 `DashScopeChatModel` 的配置、参数控制与思考模式开启 |
| [`03_formatter_mapping.py`](03_formatter_mapping.py) | 演示 `OpenAIMultiAgentFormatter` 如何把多 Agent 消息序列映射为标准 API 输入 |
