"""AgentScope 1.0 FanoutPipeline 并行分发与多专家评审 Demo

知识点：
1. FanoutPipeline 并行广播分发机制 (基于 asyncio.gather 并发加速)
2. 多专家 Agent 从不同维度独立评估同一份输入
3. 汇总聚合器 (Aggregator) 对 Fanout 返回的 list[Msg] 进行综合裁决
"""

import asyncio
from collections.abc import Sequence

from agentscope.agent import AgentBase
from agentscope.message import Msg
from agentscope.pipeline import FanoutPipeline


class DomainExpertAgent(AgentBase):
    """领域特长评审专家"""

    def __init__(self, name: str, domain: str, focus: str) -> None:
        super().__init__()
        self.name = name
        self.domain = domain
        self.focus = focus

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        text = msg.get_text_content() if isinstance(msg, Msg) else ""
        print(f"🔍 [{self.name}] 正在从【{self.domain}】维度独立审查...")
        await asyncio.sleep(0.1)  # 模拟异步并行推理耗时

        critique = (
            f"【{self.name} - {self.domain}评估】\n"
            f"关注重点：{self.focus}\n"
            f"针对方案（{text}）：评估认为架构设计符合基本要求，评定为通过。"
        )

        return Msg(
            name=self.name,
            role="assistant",
            content=critique,
            metadata={"domain": self.domain, "approved": True}
        )


class TechCommitteeChairAgent(AgentBase):
    """技术委员会主席：负责汇总各方评审意见"""

    def __init__(self, name: str = "Chairperson") -> None:
        super().__init__()
        self.name = name

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        # 当输入是一组 Msg 时，逐项提取
        review_msgs: list[Msg] = msg if isinstance(msg, list) else ([msg] if msg else [])

        all_opinions = []
        for r in review_msgs:
            all_opinions.append(f"- [{r.name}]: {r.get_text_content().splitlines()[0]}")

        summary = (
            f"🏛️ 【技术委员会决议 - 由 {self.name} 签发】\n"
            f"收集到 {len(review_msgs)} 位专家的并行审查意见：\n"
            + "\n".join(all_opinions)
            + "\n最终裁决：一致通过，准予进入立项开发环节！"
        )

        return Msg(name=self.name, role="assistant", content=summary)


async def demo_fanout_pipeline() -> None:
    print("=== 演示 2：FanoutPipeline 并行分发与汇总裁决 ===")

    # 1. 实例化三大独立评审专家
    security_expert = DomainExpertAgent("SecAuditor", "网络安全与数据隐私", "零信任与传输加密")
    perf_expert = DomainExpertAgent("PerfOptimizer", "高并发与性能指标", "P99 延迟与 Redis 缓存击穿")
    cost_expert = DomainExpertAgent("FinOpsLead", "云基础设施成本", "服务器带宽与算力成本预算")

    # 2. 创建 Fanout 并行管道
    fanout = FanoutPipeline(
        agents=[security_expert, perf_expert, cost_expert],
        enable_gather=True  # 启用并发执行
    )

    # 3. 待审方案提案
    proposal = Msg(
        name="ProjectOwner",
        role="user",
        content="方案提案：采用 Kubernetes 部署分布式微服务，外挂 Redis Cluster 做热点秒杀缓存。"
    )

    print(f">>> 提案发布: {proposal.content}")
    print(">>> 启动 Fanout 并发广播分发...")

    # 执行并行广播，返回 list[Msg]
    expert_reviews = await fanout(proposal)
    print(f"\n>>> 并行审查完成，成功收集到 {len(expert_reviews)} 份专家报告。")

    # 4. 汇总到技术委员会主席综合决策
    chair = TechCommitteeChairAgent()
    final_resolution = await chair(expert_reviews)

    print("\n" + "=" * 50)
    print(final_resolution.content)
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(demo_fanout_pipeline())
