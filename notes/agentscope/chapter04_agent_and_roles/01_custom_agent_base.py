"""AgentScope 1.0 继承 AgentBase 实现自定义领域智能体 Demo

知识点：
1. 继承 AgentBase 的标准模板结构
2. 实现 async def reply() 与 async def observe()
3. 智能体内部状态管理与调用计数
4. 使用 await agent(msg) 进行函数式多轮对话
"""

import asyncio
from collections.abc import Sequence

from agentscope.agent import AgentBase
from agentscope.message import Msg


class CodeReviewerAgent(AgentBase):
    """自定义代码评审专家智能体"""

    def __init__(self, name: str, strict_mode: bool = True) -> None:
        super().__init__()
        self.name = name
        self.strict_mode = strict_mode
        self.review_count: int = 0
        self.observed_msgs: list[Msg] = []

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        """核心业务逻辑：分析接收到的代码并给出结构化评审建议"""
        self.review_count += 1
        raw_text = msg.get_text_content() if isinstance(msg, Msg) else "无输入内容"

        # 模拟领域专家评审规则分析
        findings = []
        if "eval(" in raw_text or "exec(" in raw_text:
            findings.append("【高危安全隐患】检测到危险函数 eval/exec，存在任意代码执行漏洞！")
        if "import *" in raw_text:
            findings.append("【代码坏味道】检测到通配符导入 (import *)，严重污染全局命名空间。")
        if not findings:
            findings.append("【质量良好】未发现明显语法与安全违规。")

        severity = "HIGH" if "【高危" in "".join(findings) else "NORMAL"

        review_report = (
            f"=== {self.name} 代码评审报告 (第 {self.review_count} 次) ===\n"
            + "\n".join(f"- {f}" for f in findings)
            + f"\n评审结论: {'严格拒绝并要求整改' if severity == 'HIGH' else '建议合入主分支'}"
        )

        response_msg = Msg(
            name=self.name,
            role="assistant",
            content=review_report,
            metadata={"review_count": self.review_count, "severity": severity}
        )

        return response_msg

    async def observe(self, msg: Msg | Sequence[Msg] | None = None) -> None:
        """单向倾听外部广播，记录会话上下文但不回复"""
        if isinstance(msg, Msg):
            self.observed_msgs.append(msg)
            print(f"[{self.name} 默默观察到广播] 来自 {msg.name}: {msg.get_text_content()[:30]}")


async def demo_custom_agent() -> None:
    print("=== 演示 1：继承 AgentBase 打造领域专属智能体 ===")

    # 1. 实例化专家 Agent
    reviewer = CodeReviewerAgent(name="SeniorAuditor", strict_mode=True)

    # 2. 模拟外部发来一段有漏洞的代码
    bad_code_msg = Msg(
        name="JuniorDeveloper",
        role="user",
        content="def run_dynamic(user_str):\n    return eval(user_str)"
    )

    print("\n>>> 提交待审查代码...")
    # 通过直接调用 reviewer(bad_code_msg) 触发 reply
    response_1 = await reviewer(bad_code_msg)
    print(response_1.content)
    print(f"元数据标签: {response_1.metadata}")

    # 3. 模拟第二轮提交一段规范代码
    clean_code_msg = Msg(
        name="JuniorDeveloper",
        role="user",
        content="def add(a: int, b: int) -> int:\n    return a + b"
    )

    print("\n>>> 提交修改后合规代码...")
    response_2 = await reviewer(clean_code_msg)
    print(response_2.content)

    # 4. 模拟 observe 广播功能
    broadcast = Msg(name="Admin", role="system", content="代码审查服务即将于 10 分钟后例行维护。")
    await reviewer.observe(broadcast)
    print(f">>> 累计静默观察消息数: {len(reviewer.observed_msgs)}")


if __name__ == "__main__":
    asyncio.run(demo_custom_agent())
