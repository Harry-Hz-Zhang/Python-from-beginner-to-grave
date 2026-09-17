"""AgentScope 1.0 UserAgent 人机交互与自定义输入劫持 Demo

知识点：
1. UserAgent 在 AgentScope 中充当人机回环 (Human-in-the-loop) 的关键角色
2. 默认的 TerminalUserInput 控制台输入机制
3. 通过 override_instance_input_method 注入自定义队列输入（支持单元测试、Web 前端与 Mock）
4. 构建无需控制台阻塞的人机双向审批回路
"""

import asyncio

from agentscope.agent import UserAgent, UserInputBase, UserInputData
from agentscope.message import Msg, TextBlock


class MockQueueUserInput(UserInputBase):
    """自定义模拟输入驱动器：可对接消息队列、Redis、WebSocket 或自动化测试桩"""

    def __init__(self, predefined_answers: list[str]) -> None:
        super().__init__()
        self.answers = predefined_answers
        self.cursor = 0

    async def __call__(
        self,
        agent_id: str,
        agent_name: str,
        *args,
        **kwargs
    ) -> UserInputData:
        """核心异步拦截方法：从预设队列中模拟人类输入"""
        if self.cursor < len(self.answers):
            selected = self.answers[self.cursor]
            self.cursor += 1
        else:
            selected = "默认确认通过"

        print(f"\n[模拟外部人类输入渠道] 用户确认提交: '{selected}'")

        # 返回统一封装的 UserInputData，其中包含 TextBlock
        return UserInputData(blocks_input=[TextBlock(type="text", text=selected)])


async def demo_user_agent() -> None:
    print("=== 演示 2：UserAgent 交互与输入劫持机制 ===")

    # 1. 实例化 UserAgent 代表产品负责人
    po_user_agent = UserAgent(name="ProductOwner")

    # 2. 覆盖其底层输入驱动（在非终端批处理/CI/Web 环境下极其关键）
    simulated_answers = [
        "第一版原型通过，可以进入研发环节。",
        "要求增加权限校验，暂不批准发布。"
    ]
    po_user_agent.override_instance_input_method(MockQueueUserInput(simulated_answers))

    # 3. 智能体向下提问
    req_msg_1 = Msg(
        name="DevLead",
        role="assistant",
        content="需求文档 PRD-001 已完成撰写，请 PO 审批确认。"
    )

    print("\n>>> 研发负责人向 PO 提起第一轮审批...")
    user_decision_1 = await po_user_agent(req_msg_1)
    print(f">>> PO 审批结果返回: {user_decision_1.get_text_content()}")

    req_msg_2 = Msg(
        name="DevLead",
        role="assistant",
        content="上线部署申请已就绪，请求最终发布授权。"
    )

    print("\n>>> 研发负责人向 PO 提起第二轮审批...")
    user_decision_2 = await po_user_agent(req_msg_2)
    print(f">>> PO 审批结果返回: {user_decision_2.get_text_content()}")


if __name__ == "__main__":
    asyncio.run(demo_user_agent())
