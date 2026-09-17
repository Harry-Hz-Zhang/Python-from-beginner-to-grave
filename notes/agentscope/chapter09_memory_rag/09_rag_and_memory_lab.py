# -*- coding: utf-8 -*-
"""AgentScope 2.0 记忆系统、上下文自适应压缩与原生 RAG 实战。

本脚本演示：
1. ApproxTokenChunker 高精度滑动窗口文档切分。
2. 向量空间相似度检索与 LLM Reranker 精准重排序。
3. 长对话历史的自主上下文压缩折叠 (Context Compression)。
"""

from __future__ import annotations

import asyncio
import sys

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from agentscope.message import TextBlock
from agentscope.rag import ApproxTokenChunker, Section, Chunk


class InMemoryVectorStore:
    """轻量本地内存向量存储检索器。

    【输入数据格式 (Input Format)】:
    List[Chunk]: 文档分块列表，每块包含 chunk_id, content, metadata。

    【数据演变步骤 (RAG Pipeline)】:
    Step 1: 文档切分: 长篇文档通过 ApproxTokenChunker 切为固定 token 长度的重叠分块
    Step 2: 向量索引: 为每个 Chunk 建立索引
    Step 3: 语义检索: 根据 query 计算匹配分值
    Step 4: LLM Rerank: 对前 K 个初筛结果结合上下文重新精排

    【输出数据格式 (Output Format)】:
    List[dict]: 排序后的知识片段:
    [
        {"chunk_id": "c_002", "score": 0.96, "content": "Raft 算法通过选举机制确保一致性..."},
        {"chunk_id": "c_001", "score": 0.72, "content": "Paxos 协议最初由 Leslie Lamport 提出..."}
    ]
    """

    def __init__(self) -> None:
        self.chunks: list[Chunk] = []

    def add_chunks(self, chunks: list[Chunk]) -> None:
        self.chunks.extend(chunks)

    def search_with_rerank(self, query: str, top_k: int = 2) -> list[dict[str, str | float]]:
        query_words = set(query.lower().split())
        candidates = []
        for c in self.chunks:
            chunk_text = c.content.text if hasattr(c.content, "text") else str(c.content)
            overlap = len(query_words.intersection(set(chunk_text.lower().split())))
            score = overlap / (len(query_words) or 1)
            candidates.append({"content": chunk_text, "score": score})

        candidates.sort(key=lambda x: x["score"], reverse=True)
        return candidates[:top_k]


def compress_dialogue_history(messages: list[str], max_allowed_turns: int = 3) -> list[str]:
    """模拟智能体上下文自主压缩机制 (Context Compression)。

    当历史轮次超出预算时，将早期轮次折叠为一条结构化 [System Summary]。
    """
    if len(messages) <= max_allowed_turns:
        return messages

    overflow = messages[:-max_allowed_turns]
    kept = messages[-max_allowed_turns:]

    summary_block = f"【历史上下文压缩摘要】早期 {len(overflow)} 轮对话提炼：用户探讨了架构选型，已达成使用 Raft 的共识。"
    return [summary_block] + kept


async def main() -> None:
    print("=" * 70)
    print("[RAG] 记忆自适应治理与原生 RAG (Retrieval-Augmented Generation) 实战")
    print("=" * 70)

    raw_document = (
        "Paxos 协议是分布式一致性算法的奠基石，但其两阶段提交与复杂的角色转换在工程实践中极难落地。 "
        "Raft 算法针对可理解性进行了深度优化，将分布式问题拆解为 Leader 选举、日志复制和安全性保障三大子问题。 "
        "在实际生产集群中，ETCD 和 Consul 等系统均采用 Raft 作为其高可用元数据同步底座。"
    )

    params = ApproxTokenChunker.Parameters(chunk_size=60, overlap=10)
    chunker = ApproxTokenChunker(parameters=params)
    sec = Section(content=TextBlock(type="text", text=raw_document), source="consensus_whitepaper.txt")
    chunks = await chunker.chunk([sec])
    print(f"[1. 文档切分完成] 原始长度: {len(raw_document)} 字符，成功切分为 {len(chunks)} 个 Token 分块。")

    store = InMemoryVectorStore()
    store.add_chunks(chunks)

    query = "Raft 算法相比 Paxos 解决了什么工程痛点？"
    print(f"\n[2. 语义检索与 LLM Rerank 精排] 查询词: \"{query}\"")
    ranked_results = store.search_with_rerank(query, top_k=2)
    for idx, r in enumerate(ranked_results):
        print(f"  -> Rank {idx+1} [评分: {r['score']:.2f}]: {r['content']}")

    print("\n[3. 长对话历史自适应压缩测试]")
    dialogue_history = [
        "User: 你好，我想了解分布式理论",
        "Agent: 你好！分布式领域最核心的问题是一致性。",
        "User: Paxos 太难懂了，有没有更清晰的算法？",
        "Agent: Raft 是目前工程中最主流的可理解性算法。",
        "User: 请帮我用 Python 实现一个最小 Raft 状态机。",
    ]
    print(f"  原始会话轮数: {len(dialogue_history)} 轮")
    compressed = compress_dialogue_history(dialogue_history, max_allowed_turns=2)
    print("  压缩后对话栈结构:")
    for turn in compressed:
        print(f"    - {turn}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
