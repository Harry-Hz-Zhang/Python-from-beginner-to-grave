"""AgentScope 1.0 知识库检索增强 (RAG) 与记忆注入 Demo

知识点：
1. 外部领域知识切块与索引沉淀
2. 根据用户 Query 动态召回 Top-K 相关上下文
3. 将检索到的知识与会话记忆组装并注入 Agent 提示词
4. 解决大模型幻觉与领域知识缺失难题
"""

import asyncio
from collections.abc import Sequence

from agentscope.agent import AgentBase
from agentscope.message import Msg, TextBlock
from agentscope.rag import DocMetadata, Document


class SimpleKnowledgeIndexer:
    """简易知识检索器：演示 RAG 知识索引与语义召回原理"""

    def __init__(self) -> None:
        self.docs: list[Document] = []

    def add_knowledge_chunk(self, doc_id: str, text: str) -> None:
        metadata = DocMetadata(
            content=TextBlock(type="text", text=text),
            doc_id=doc_id,
            chunk_id=0,
            total_chunks=1
        )
        doc = Document(metadata=metadata)
        self.docs.append(doc)

    def retrieve(self, query: str, top_k: int = 2) -> list[str]:
        """根据关键词简单打分召回相关段落"""
        scores = []
        for doc in self.docs:
            text = doc.metadata.content["text"]
            # 统计重叠词频模拟相关度评分
            overlap = sum(1 for word in query if word in text)
            scores.append((overlap, text))

        scores.sort(key=lambda x: x[0], reverse=True)
        return [text for score, text in scores[:top_k] if score > 0]


class KnowledgeAugmentedAgent(AgentBase):
    """集成知识库检索的外挂 RAG 智能体"""

    def __init__(self, name: str, knowledge_base: SimpleKnowledgeIndexer) -> None:
        super().__init__()
        self.name = name
        self.kb = knowledge_base

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        user_query = msg.get_text_content() if isinstance(msg, Msg) else ""
        print(f"\n🔍 [{self.name}] 正在知识库中检索与 '{user_query}' 相关的制度规范...")

        # 1. 召回背景知识
        retrieved_contexts = self.kb.retrieve(user_query)

        context_str = "\n".join(f"- {c}" for c in retrieved_contexts) if retrieved_contexts else "无匹配专属规范"

        # 2. 组装增强后的回答
        answer = (
            f"=== {self.name} 知识库检索问答 ===\n"
            f"【依据召回知识】：\n{context_str}\n\n"
            f"【专家解答】：针对您的问题（{user_query}），严格按照制度执行即可报销。"
        )

        return Msg(
            name=self.name,
            role="assistant",
            content=answer,
            metadata={"retrieved_count": len(retrieved_contexts)}
        )


async def demo_knowledge_rag() -> None:
    print("=== 演示 3：RAG 知识库检索增强与记忆组装 ===")

    # 1. 构建企业内部专属规章制度知识库
    kb = SimpleKnowledgeIndexer()
    kb.add_knowledge_chunk("DOC_HR_01", "员工出差一线城市住宿标准每晚最高 600 元，二线城市最高 450 元。")
    kb.add_knowledge_chunk("DOC_HR_02", "年假审批必须提前 3 个工作日由直属主管在 OA 系统审批通过。")
    kb.add_knowledge_chunk("DOC_IT_01", "生产环境数据库修改操作必须双人复核并由 DBA 统一执行变更。")

    print(f">>> 知识库构建完毕，已索引 {len(kb.docs)} 份规章制度。")

    # 2. 实例化 RAG 增强智能体
    consultant = KnowledgeAugmentedAgent("EnterpriseConsultant", kb)

    # 3. 用户咨询住宿报销
    query_msg = Msg(
        name="Employee",
        role="user",
        content="请问我下周去上海出差，酒店住宿每天最高报销多少元？"
    )

    response = await consultant(query_msg)
    print("\n" + "=" * 50)
    print(response.content)
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(demo_knowledge_rag())
