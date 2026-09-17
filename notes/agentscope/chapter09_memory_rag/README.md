# 第九章：记忆体系、上下文自适应治理与原生 RAG (Memory, Context & RAG)

## 1. 上下文膨胀痛点与自适应压缩

在长时间多轮对话中，未经治理的上下文会导致：
* **Attention 稀释**：大模型注意力涣散，遗忘早期核心指令。
* **计费失控**：每轮交互重复携带大量冗余历史，Token 消耗呈平方级激增。

### AgentScope 2.0 解决方案：
1. **Agent-driven Context Compression（智能体驱动上下文自适应压缩）**：提供专门的压缩工具，当检测到上下文接近限额时，自主唤醒记忆总结机制将早期多轮对话折叠压缩。
2. **工具结果紧凑化 (`compact`)**：已验证成功的中间工具输出会被自动剥离详细 payload，仅保留紧凑的完成标记。

---

## 2. 长期记忆中间件与原生 RAG

### 2.1 记忆后端扩展
* `AgenticMemoryMiddleware`：以独立 Agent 视角反思与提炼记忆。
* `Mem0Middleware`：集成 Mem0，实现跨天、跨会话的用户偏好持久化画像。
* `ReMeMiddleware`：阿里自研持久化记忆集成。

### 2.2 原生 RAG 模块架构 (`agentscope.rag`)
彻底摆脱对繁重外部 RAG 库的依赖，内置自研高效套件：
* **解析器矩阵 (`ParserBase`)**：`PDFParser`, `WordParser`, `ExcelParser`, `PPTParser`, `TextParser`, `ImageParser`。
* **高精度切分器 (`ApproxTokenChunker`)**：精准基于 Token 长度滑动切分文档。
* **多向量库适配 (`VectorStoreBase`)**：`MilvusLiteStore`, `QdrantStore`, `ElasticsearchStore`, `MongoDBStore`。
* **LLM Rerank 重排器**：对初步语义召回的候选文档块进行二次精度打分。

---

## 3. 章节实战代码导读

见 `09_rag_and_memory_lab.py`：
1. **文档切分与向量索引构建**：使用 `ApproxTokenChunker` 切分长文本。
2. **多路召回与重排序模拟**：展示从初筛到 Rerank 的精度提升。
3. **上下文动态注入与历史对话压缩**：演示长会话折叠效果。
