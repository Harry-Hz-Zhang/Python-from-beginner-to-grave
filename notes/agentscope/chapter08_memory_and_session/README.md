# 第八章：记忆架构与跨会话状态沉淀 (Memory & Session)

## 1. 章节导读

在长周期、多轮次或跨任务的 Agent 应用中，**记忆（Memory）与会话状态管理（Session Management）** 是智能体保持上下文连贯性与个性化的基石。

AgentScope 将记忆与状态系统清晰地拆分为两大层次：
1. **工作记忆 (Working Memory)**：
   - `InMemoryMemory`：轻量级内存消息栈，纳管单次交互过程中的消息队列、标签过滤与窗口裁剪。
   - `AsyncSQLAlchemyMemory` / `RedisMemory`：支持异步数据库与 Redis 高性能外部存储。
2. **持久化会话管理器 (Session Management)**：
   - `JSONSession`：支持以 `(user_id, session_id)` 为维度将 Agent 实例、Memory 与状态模块原子化持久化至本地 JSON 文件。
   - `RedisSession`：用于云端分布式高并发多租户服务。
3. **长期记忆与知识库 (Long-term Memory & RAG)**：
   - 结合向量数据库与知识检索器，实现跨越多个会话周期的历史偏好沉淀与外部私有知识库增强。

---

## 2. 状态保存与会话恢复架构

```mermaid
graph TD
    subgraph AgentRuntime ["运行时智能体实例"]
        Agent["ReActAgent / AgentBase"]
        Mem["InMemoryMemory (工作记忆)"]
        Agent --> Mem
    end

    subgraph SessionStorage ["会话持久化层 (JSONSession)"]
        Dump["session.save_session_state(session_id, user_id, ...)"]
        Load["session.load_session_state(session_id, user_id, ...)"]
        File[("本地磁盘 JSON: {user_id}_{session_id}.json")]
    end

    Mem -- 导出 state_dict --> Dump
    Dump --> File
    File --> Load
    Load -- 恢复 load_state_dict --> Mem
```

---

## 3. 本章代码清单

| 脚本文件 | 演示重点 |
| :--- | :--- |
| [`01_in_memory_management.py`](01_in_memory_management.py) | 演示 `InMemoryMemory` 消息存取、状态导出、容量统计与记忆标签清理 |
| [`02_json_session_persistence.py`](02_json_session_persistence.py) | 演示 `JSONSession` 多租户会话持久化保存与断点无缝热加载恢复 |
| [`03_knowledge_rag_concept.py`](03_knowledge_rag_concept.py) | 演示本地知识库语义检索与记忆上下文动态装配进 Agent 系统提示词 |
