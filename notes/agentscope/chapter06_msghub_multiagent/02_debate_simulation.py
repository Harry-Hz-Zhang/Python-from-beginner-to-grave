"""AgentScope 1.0 辩论赛多角色博弈与裁判裁决 Demo

知识点：
1. 经典多智能体辩论拓扑 (Debate Pattern)
2. 正方、反方与主持人的交替发言与反驳
3. 裁判智能体 (Judge) 静默观察 (Observe-only) 并产出结构化评决
"""

import asyncio
from collections.abc import Sequence

from agentscope.agent import AgentBase
from agentscope.message import Msg
from agentscope.pipeline import MsgHub


class DebaterAgent(AgentBase):
    """辩手智能体"""

    def __init__(self, name: str, stance: str, arguments: list[str]) -> None:
        super().__init__()
        self.name = name
        self.stance = stance
        self.arguments = arguments
        self.turn = 0
        self.heard_arguments: list[Msg] = []

    async def observe(self, msg: Msg | Sequence[Msg] | None = None) -> None:
        """接收房间内的其他广播"""
        if isinstance(msg, Msg):
            self.heard_arguments.append(msg)

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        self.turn += 1
        arg = self.arguments[self.turn - 1] if self.turn <= len(self.arguments) else "重申我方观点，坚决捍卫立场！"
        print(f"\n🎤 [{self.name} (立场: {self.stance})] 发表第 {self.turn} 轮辩词:")
        content = f"【{self.name} | {self.stance}】：{arg}"
        return Msg(name=self.name, role="assistant", content=content)


class JudgeAgent(AgentBase):
    """裁判智能体：全程只观察不发言，直到最后评判"""

    def __init__(self, name: str = "ChiefJudge") -> None:
        super().__init__()
        self.name = name
        self.hearing_log: list[Msg] = []

    async def observe(self, msg: Msg | Sequence[Msg] | None = None) -> None:
        if isinstance(msg, Msg) and msg.name != self.name:
            self.hearing_log.append(msg)

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        """辩论赛结束，基于全程监听记录做出裁决"""
        print(f"\n⚖️  [{self.name}] 正在综合 {len(self.hearing_log)} 轮发言做出裁判裁决...")
        verdict = (
            f"=== 🏆 辩论赛最终裁决书 - 由 {self.name} 宣判 ===\n"
            f"全程有效陈词记录: {len(self.hearing_log)} 条\n"
            "评语：正方在灵活性与工程易用性上论据充分，反方在复杂工业状态确定性上分析深刻。\n"
            "综合判定：正方论证更具实操落地价值，正方获胜！"
        )
        return Msg(name=self.name, role="assistant", content=verdict)


async def demo_debate() -> None:
    print("=== 演示 2：辩论赛多角色博弈与中立裁判 ===")

    # 1. 设定辩题与角色
    topic = "辩题：大型智能体架构是否应该全面拥抱原生 Python 控制流？"

    pro = DebaterAgent(
        name="Pro_Alice",
        stance="正方 (支持原生控制流)",
        arguments=[
            "原生控制流完全复用 Python 的 if/while/for 调试栈，学习成本极低。",
            "专有图引擎往往强迫开发者写配置字典，割裂了原本清晰的调试断点。"
        ]
    )

    con = DebaterAgent(
        name="Con_Bob",
        stance="反方 (支持专有图状态机)",
        arguments=[
            "专有图可以在编译期进行状态拓扑校验，防止环路死锁。",
            "在需要复杂回溯重试（Time-travel）与持久化检查点的场景下，图更稳健。"
        ]
    )

    judge = JudgeAgent()

    # 2. 建立辩论大厅 MsgHub
    announcement = Msg(name="Moderator", role="system", content=f"各位辩手与评委好！{topic}")

    async with MsgHub(participants=[pro, con, judge], announcement=announcement):
        # 第一轮交锋
        await pro()
        await con()

        # 第二轮交锋
        await pro()
        await con()

        # 裁判出面总结与裁决
        final_verdict = await judge()

    print("\n" + "=" * 50)
    print(final_verdict.content)
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(demo_debate())
