"""AgentScope 1.0 MsgHub 消息广播中枢 Demo

知识点：
1. MsgHub 异步上下文管理器生命周期 (async with MsgHub)
2. announcement 开场广播机制
3. 参与者自动广播与 observe 自动同步机制
4. 避免手工分发带来的 $O(N^2)$ 复杂度
"""

import asyncio
from collections.abc import Sequence

from agentscope.agent import AgentBase
from agentscope.message import Msg
from agentscope.pipeline import MsgHub


class ParticipantAgent(AgentBase):
    """研讨室参会成员智能体"""

    def __init__(self, name: str, profession: str) -> None:
        super().__init__()
        self.name = name
        self.profession = profession
        self.inbox: list[Msg] = []

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        """发言人表达自身见解"""
        print(f"\n🗣️  [{self.name} ({self.profession})] 正在发言...")
        statement = f"我是{self.name}，从{self.profession}角度，我认为系统首先必须保证高可用与可观测性。"
        return Msg(name=self.name, role="assistant", content=statement)

    async def observe(self, msg: Msg | Sequence[Msg] | None = None) -> None:
        """倾听并记录房间内其他人的发言"""
        if isinstance(msg, Msg):
            self.inbox.append(msg)
            print(f"   👂 [{self.name}] 听到了来自 [{msg.name}] 的发言: {msg.get_text_content()[:25]}...")


async def demo_msghub_broadcast() -> None:
    print("=== 演示 1：MsgHub 自动消息广播中枢 ===")

    # 1. 实例化三位不同背景的参会专家
    alice = ParticipantAgent("Alice", "云原生架构师")
    bob = ParticipantAgent("Bob", "DBA 数据库专家")
    carol = ParticipantAgent("Carol", "业务中台负责人")

    # 2. 准备会议开场公告
    kickoff_announcement = Msg(
        name="MeetingHost",
        role="system",
        content="欢迎三位专家，本次架构评审会正式开始，请逐一发表初步技术意见。"
    )

    print(">>> 正在拉起 MsgHub 讨论室...")

    # 3. 进入 MsgHub 上下文
    async with MsgHub(
        participants=[alice, bob, carol],
        announcement=kickoff_announcement
    ):
        print(">>> 讨论室建立完毕，已向全体成员推送开场公告！\n")

        # 4. 依次发言，注意：每次发言后，其余成员无需手动通知，将自动触发其 observe 机制
        await alice()
        await bob()

    print("\n>>> 会议结束，退出 MsgHub 讨论室。")
    print(f">>> Alice 收集到的背景消息数: {len(alice.inbox)}")
    print(f">>> Bob 收集到的背景消息数: {len(bob.inbox)}")
    print(f">>> Carol 收集到的背景消息数: {len(carol.inbox)}")


if __name__ == "__main__":
    asyncio.run(demo_msghub_broadcast())
