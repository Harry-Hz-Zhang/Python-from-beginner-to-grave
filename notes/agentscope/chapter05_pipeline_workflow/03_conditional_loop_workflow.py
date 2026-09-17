"""AgentScope 1.0 条件分支与循环自愈工作流 Demo

知识点：
1. 原生 Python 控制流 (while/if/else) 在 AgentScope 中的巨大优势
2. 循环自愈工作流：代码生成 -> 测试运行 -> 错误反哺 -> 自我修复
3. 最大重试轮次防护 (Max Retries) 与提前收敛中断 (Early Exit)
"""

import asyncio
from collections.abc import Sequence

from agentscope.agent import AgentBase
from agentscope.message import Msg


class CodeGeneratorAgent(AgentBase):
    """代码生成与修复智能体"""

    def __init__(self, name: str = "Developer") -> None:
        super().__init__()
        self.name = name
        self.iteration: int = 0

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        self.iteration += 1
        feedback = msg.get_text_content() if isinstance(msg, Msg) else ""

        print(f"\n💻 [{self.name}] 正在进行第 {self.iteration} 次代码编写/修复 (参考反馈: {feedback[:30]}...)...")

        # 模拟第一次生成带 Bug 的代码，后续根据反馈逐步修复
        if self.iteration == 1:
            code_snippet = "def divide(a, b):\n    return a / b  # 存在未处理 b==0 的 Bug"
        else:
            code_snippet = (
                "def divide(a, b):\n"
                "    if b == 0:\n"
                "        raise ValueError('除数不能为0')\n"
                "    return a / b"
            )

        return Msg(
            name=self.name,
            role="assistant",
            content=code_snippet,
            metadata={"iteration": self.iteration}
        )


class TestRunnerAgent(AgentBase):
    """自动化测试校验智能体"""

    def __init__(self, name: str = "TestRunner") -> None:
        super().__init__()
        self.name = name

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        code = msg.get_text_content() if isinstance(msg, Msg) else ""
        print(f"🧪 [{self.name}] 正在执行自动化测试用例集...")

        # 模拟测试逻辑：检查是否对除零进行了防护
        if "raise ValueError" in code or "b == 0" in code:
            test_passed = True
            report = "✅ 所有单测用例 (包括除零边界测试) 全部通过！"
        else:
            test_passed = False
            report = "❌ 测试用例用例 test_divide_zero 失败: ZeroDivisionError 未捕获！"

        return Msg(
            name=self.name,
            role="assistant",
            content=report,
            metadata={"passed": test_passed}
        )


async def demo_conditional_loop() -> None:
    print("=== 演示 3：条件循环与代码自愈 (Self-Healing Loop) ===")

    developer = CodeGeneratorAgent()
    tester = TestRunnerAgent()

    max_retries = 3
    current_attempt = 0
    test_passed = False

    # 初始需求
    current_msg = Msg(
        name="User",
        role="user",
        content="请实现一个安全的除法函数 divide(a, b)。"
    )

    while current_attempt < max_retries and not test_passed:
        current_attempt += 1
        print(f"\n==================== 迭代轮次 #{current_attempt} ====================")

        # 1. 开发 Agent 生成/修复代码
        code_msg = await developer(current_msg)
        print(f"产出代码:\n{code_msg.content}")

        # 2. 测试 Agent 运行校验
        test_msg = await tester(code_msg)
        print(f"测试反馈: {test_msg.content}")

        # 3. 检查收敛条件
        if test_msg.metadata.get("passed"):
            test_passed = True
            print(f"\n🎉 目标达成！代码在第 {current_attempt} 轮通过全部验证，提前退出循环。")
            break
        else:
            print("⚠️ 测试未通过，将错误日志反哺给开发者进行下一轮修复...")
            current_msg = test_msg

    if not test_passed:
        print("\n❌ 超过最大迭代上限，代码未完全修复，请人工介入。")


if __name__ == "__main__":
    asyncio.run(demo_conditional_loop())
