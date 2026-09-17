# 第四章：统一智能体基石与前沿角色 (Agent, Realtime & A2A)

## 1. 统一核心智能体：`Agent`

### 1.1 1.x 冗余继承体系的终结
在 AgentScope 1.x 中，存在 `DialogAgent`、`DictDialogAgent`、`UserAgent`、`ReActAgent` 等各种松散子类，开发者在需要“既能结构化输出，又能调用工具，还要处理用户输入”时陷入多重继承或改写困难的尴尬境地。

在 2.0 中，**`Agent` 成为了唯一的核心全能一等公民**：
* 内置 ReAct 推理-行动闭环。
* 内置自动 Schema 结构化验证与自愈重试。
* 内置多模态输入输出处理。
* 内置中断与状态保存。

### 1.2 核心交互契约：`reply` 与 `reply_stream`

```python
# 1. 适合后台批处理 / 单元测试
async def reply(x: Optional[Union[Msg, Sequence[Msg], str]] = None) -> Msg

# 2. 适合现代 Web 前端 / 实时交互应用 (驱动事件总线)
async def reply_stream(x: Optional[Union[Msg, Sequence[Msg], str]] = None) -> AsyncIterator[AgentEvent]
```

---

## 2. 前沿专用智能体

### 2.1 `RealtimeAgent`：端到端全双工实时语音
* 传统链路：用户语音 -> ASR -> LLM 文本 -> TTS -> 播放音频（延迟高达 2~3 秒）。
* `RealtimeAgent`：直连 DashScope Qwen-Audio、OpenAI Realtime API，音频流进音频流出，内置打断判定（VAD）与低延迟传输协议。

### 2.2 `A2AAgent`：Agent-to-Agent 开放互联协议
* 不受限于单一代码库或进程。
* 遵循统一 A2A 协议规范，使得 AgentScope 智能体可以像调用普通 API 一样调用部署在远程机房或第三方框架构建的外部智能体。

---

## 3. 章节实战代码导读

见 `04_unified_agent_lab.py`：
1. **ReAct 状态机循环验证**：实现推理 -> 工具决策 -> 结果反哺 -> 总结回复的完整回路。
2. **`reply_stream` 实时驱动**：消费生成器中的 typed `AgentEvent`。
3. **Pydantic 结构化输出校验**：确保大模型输出符合业务强契约。
