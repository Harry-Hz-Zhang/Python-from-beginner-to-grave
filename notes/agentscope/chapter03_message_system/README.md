# 第三章：核心通信基石——消息系统与状态载体 (Message System)

## 1. 章节导读

在多智能体体系中，智能体之间唯一的交互介质就是**消息（Message）**。

AgentScope 将消息高度标准化为 `Msg` 类，作为通信中枢的数据包载体。无论是简单的纯文本交谈、图文混排多模态、函数/工具调用输入与输出（Tool Use & Result）、还是智能体的深度思考链（Thinking），全部统一纳管在 `Msg` 与 `ContentBlock` 体系下。

---

## 2. 消息模型与 ContentBlock 架构

```mermaid
classDiagram
    class Msg {
        +str id
        +str name
        +Literal['system', 'user', 'assistant'] role
        +Union[str, Sequence[ContentBlock]] content
        +dict metadata
        +str timestamp
        +to_dict() dict
        +from_dict(dict) Msg
        +get_text_content() str
        +has_content_blocks() bool
    }

    class ContentBlock {
        <<abstract>>
    }
    class TextBlock {
        +str text
    }
    class ImageBlock {
        +URLSource | Base64Source source
    }
    class ToolUseBlock {
        +str id
        +str name
        +dict arguments
    }
    class ToolResultBlock {
        +str id
        +str name
        +Any output
    }
    class ThinkingBlock {
        +str thought
    }

    Msg o-- ContentBlock
    ContentBlock <|-- TextBlock
    ContentBlock <|-- ImageBlock
    ContentBlock <|-- ToolUseBlock
    ContentBlock <|-- ToolResultBlock
    ContentBlock <|-- ThinkingBlock
```

### 关键属性与设计规范：
1. **`name`**：发言者标识。在多 Agent 交互中用于区分不同的发言主体（如 `Reviewer`, `Coder`, `User`）。
2. **`role`**：角色类型，严格遵循 `system`、`user`、`assistant`。
3. **`content`**：既支持直接传入普通纯文本字符串 `str`，也支持传入由多个 `ContentBlock` 构成的序列，实现多模态与工具调用的混合表达。
4. **`metadata`**：业务自定义字段字典（如 `step_id`, `tokens`, `latency_ms`），不影响核心通信逻辑，但在审计与排错时极其重要。
5. **持久化支持**：内置 `to_dict()` 与 `from_dict()`，天然契合 JSON 与 JSON Lines 格式存储。

---

## 3. 本章代码清单

| 脚本文件 | 演示重点 |
| :--- | :--- |
| [`01_msg_fundamentals.py`](01_msg_fundamentals.py) | 演示 `Msg` 的构建、属性访问、`get_text_content()` 提取与 metadata 元数据挂载 |
| [`02_multimodal_blocks.py`](02_multimodal_blocks.py) | 演示使用 `TextBlock`、`ImageBlock`、`ToolUseBlock` 构造多模态与工具调用复合消息 |
| [`03_msg_serialization_jsonl.py`](03_msg_serialization_jsonl.py) | 演示多智能体消息历史序列化为 JSONL 文件及原子化反序列化恢复 |
