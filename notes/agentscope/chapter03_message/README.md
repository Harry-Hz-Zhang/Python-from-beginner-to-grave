# 第三章：块化消息体系与类型化事件总线 (Message Blocks & Event System)

## 1. 块化内容模型设计 (`ContentBlock`)

在 AgentScope 2.0 中，彻底摒弃了 1.x 将文字、工具指令、图片混杂在纯文本字符串中的旧模式，采用了符合前沿多模态大模型工业标准的**块化内容模型（Block-based Model）**。

### 1.1 核心 Block 类图与职责

```
                     +----------------------+
                     |  ContentBlock (Base) |
                     +----------------------+
                                |
     +---------------+----------+----------+---------------+
     |               |                     |               |
+------------+  +-----------------+  +---------------+  +------------+
| TextBlock  |  |  ThinkingBlock  |  | ToolCallBlock |  | DataBlock  |
+------------+  +-----------------+  +---------------+  +------------+
                                           |
                                     +-----------------+
                                     | ToolResultBlock |
                                     +-----------------+
```

1. `TextBlock`：用户或模型的自然语言文本片段。
2. `ThinkingBlock`：大模型内部深层推理链（CoT），在 UI 上可独立折叠。
3. `ToolCallBlock`：模型发起的结构化工具调用指令（包含 `id`, `name`, `arguments`）。
4. `ToolResultBlock`：环境执行工具后返回的产物，绑定调用 ID。
5. `DataBlock`：多模态媒介载荷（Base64 或远程 URL）。

---

## 2. 类型化事件总线 (`agentscope.event`)

从传统阻塞式“批处理回复”走向现代 Web 应用所需的**细粒度流式事件（Streaming Delta Events）**。

### 核心事件流序列

```
User Input
    │
    ▼
ReplyStartEvent (通知前端：智能体开始构思)
    │
    ├─► ThinkingBlockDeltaEvent (逐 Token 流式输出思考链)
    │
    ├─► TextBlockDeltaEvent (逐 Token 流式打字输出正文)
    │
    ├─► ToolCallStartEvent (通知前端：触发工具调用)
    │        │
    │        ▼
    │   RequireUserConfirmEvent (敏感操作挂起，等待人工审核)
    │        │
    │        ▼
    │   ToolResultStartEvent / EndEvent (工具执行完毕回传)
    │
    ▼
ReplyEndEvent (单轮交互收敛完成)
```

---

## 3. 章节实战代码导读

见 `03_event_stream_lab.py`：
1. **构造复杂复合消息**：在一封 `AssistantMsg` 中集成文本、思考、工具调用与多模态数据块。
2. **模拟自定义 Event 总线监听分发**：实现流式打字机渲染与思考流分类呈现。
3. **会话序列化与持久化**：将块化消息持久化为 JSONL 并完整还原对象结构。
