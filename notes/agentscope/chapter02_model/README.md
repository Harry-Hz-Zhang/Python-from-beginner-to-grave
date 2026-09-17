# 第二章：统一模型层与凭据管理体系 (Model & Credential)

## 1. 架构升级背景：为何废弃 1.x ModelWrapper

在 AgentScope 1.x 中，模型调用依托于 `ModelWrapper` 类族（如 `OpenAIChatWrapper`、`DashScopeChatWrapper`），其核心弊端如下：
1. **纯字典无校验入参**：依赖 `model_configs.json`，配置项拼写错误只有在运行时抛异常。
2. **无法原生支持新一代 Reasoning/Thinking 流**：如 DeepSeek-R1、Qwen-Thinking、Claude Extended Thinking 输出的 `<think>` 标签，旧版本需要用户自行编写复杂的正则截断。
3. **缺乏 Prompt Caching 感知**：无法统计 Anthropic 和 OpenAI 的 Prompt Cache 命中率与成本节省。

---

## 2. AgentScope 2.0 统一模型架构

### 2.1 凭据隔离体系 (`agentscope.credential`)
* `CredentialBase`：强类型凭据基类。
* `DashScopeCredential(api_key=...)`
* `OpenAICredential(api_key=..., base_url=...)`
* `DeepSeekCredential(api_key=...)`
* **多租户动态绑定**：支持在不同请求、不同用户间安全切换 API 密钥。

### 2.2 统一响应模型 (`ChatResponse` & `ChatUsage`)
* `ChatResponse` 统一封装底层各厂商异构返回：
  - `content: list[ContentBlock]`（分离后的 TextBlock 与 ThinkingBlock）。
  - `usage: ChatUsage`（统一记录输入、输出、Cache 命中 Tokens）。
  - `finish_reason: FinishedReason`。

### 2.3 Prompt Cache 降本机制
通过 `ChatUsage`，用户可以精确观测：
- `cache_creation_input_tokens`：写入缓存所消耗的 Token 数。
- `cache_input_tokens`：直接从缓存中以 10%~20% 极低单价命中的 Token 数。

---

## 3. 章节实战代码导读

见 `02_model_credential_lab.py`：
1. **主备高可用容灾 (Hot-Standby Fallback Router)**：主力模型故障/限流时，透明降级至备用模型。
2. **DeepSeek-R1 / Qwen-Thinking 思考链无缝分离**：分离思维链与正文回答。
3. **Prompt Cache 成本计量器**：实时计算缓存命中率与资金节约幅度。
