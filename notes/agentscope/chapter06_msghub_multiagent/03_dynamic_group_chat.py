"""AgentScope 1.0 动态群聊成员进出 (Dynamic Group Chat) Demo

知识点：
1. 使用 hub.add() 在会话进行中动态邀请外部专家入群
2. 使用 hub.delete() 让任务完成的专家退出广播通道
3. 保持会话上下文连续性与动态拓扑管理
"""

import asyncio
from collections.abc import Sequence

from agentscope.agent import AgentBase
from agentscope.message import Msg
from agentscope.pipeline import MsgHub


class DynamicMemberAgent(AgentBase):
    """可动态加入和退出讨论室的专家"""

    def __init__(self, name: str, role_title: str) -> None:
        super().__init__()
        self.name = name
        self.role_title = role_title
        self.heard_count: int = 0

    async def observe(self, msg: Msg | Sequence[Msg] | None = None) -> None:
        self.heard_count += 1
        if isinstance(msg, Msg):
            print(f"   📥 [{self.name}] 接收到同步消息 #{self.heard_count}: 来自 {msg.name}")

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        print(f"💬 [{self.name} ({self.role_title})] 正在发言...")
        return Msg(
            name=self.name,
            role="assistant",
            content=f"我是{self.name}，从{self.role_title}视角完成本轮建议。"
        )


async def demo_dynamic_group_chat() -> None:
    print("=== 演示 3：MsgHub 动态成员拉入与移出 ===")

    # 1. 核心常驻参会成员
    host = DynamicMemberAgent("ProjectManager", "项目负责人")
    lead_dev = DynamicMemberAgent("TechLead", "技术负责人")

    # 临时特邀专家
    dba = DynamicMemberAgent("ExternalDBA", "外部数据库顾问")

    # 2. 初始讨论室仅有项目经理与技术负责人
    announcement = Msg(name="MeetingHost", role="system", content="项目需求排期会正式开始。")

    async with MsgHub(participants=[host, lead_dev], announcement=announcement) as hub:
        print("\n>>> 阶段一：初始常驻成员讨论...")
        await host()
        await lead_dev()

        # 3. 讨论到数据库分库分表难题，动态拉入外部 DBA 顾问
        print("\n>>> 阶段二：发现数据库技术难点，动态邀请 ExternalDBA 进群...")
        hub.add(dba)

        invite_msg = Msg(
            name="TechLead",
            role="assistant",
            content="欢迎 DBA 顾问进群，请就千万级数据分表方案给出指导建议。"
        )
        await hub.broadcast(invite_msg)

        # DBA 顾问发言
        await dba()

        # 4. 数据库方案敲定后，DBA 顾问退出群聊
        print("\n>>> 阶段三：DBA 顾问发言完毕并退群，讨论室恢复常驻成员模式...")
        hub.delete(dba)

        closing_msg = Msg(name="ProjectManager", role="assistant", content="感谢 DBA，我们继续讨论前端排期。")
        await hub.broadcast(closing_msg)

    print("\n>>> 全流程结束，统计各成员接收到的广播消息数：")
    print(f"PM 接收条数: {host.heard_count}")
    print(f"TechLead 接收条数: {lead_dev.heard_count}")
    print(f"DBA 接收条数: {dba.heard_count} (仅在进群期间监听)")


if __name__ == "__main__":
    asyncio.run(demo_dynamic_group_chat())
