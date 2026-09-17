# -*- coding: utf-8 -*-
"""AgentScope 2.0 多智能体协同新范式 (Agent Team & GoalPipeline) 实战。

本脚本演示：
1. Leader-Worker 团队协作模式（架构师拆解任务，工程师编写，验收者验证）。
2. GoalPipeline 双智能体闭环机制 (Executor + Verifier 迭代校验)。
3. 基于状态机驱动的工业级多阶段 SOP 流程控制。
"""

from __future__ import annotations

import asyncio
import sys
from typing import Any
from pydantic import BaseModel

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from agentscope.agent import Agent
from agentscope.credential import OpenAICredential
from agentscope.formatter import OpenAIChatFormatter
from agentscope.message import Msg, TextBlock
from agentscope.model import ChatModelBase, ChatResponse, ChatUsage
from agentscope.pipeline import PipelineProtocol


class DummyParams(BaseModel):
    pass


class MockExecutorModel(ChatModelBase):
    """模拟开发执行者智能体模型。"""

    def __init__(self) -> None:
        super().__init__(
            credential=OpenAICredential(api_key="mock-key"),
            model="mock-executor",
            parameters=DummyParams(),
        )
        self.formatter = OpenAIChatFormatter()
        self.attempts = 0

    async def __call__(self, messages: list[Msg], **kwargs: Any) -> ChatResponse:
        self.attempts += 1
        if self.attempts == 1:
            code = "def add(a, b):\n    return a - b  # 故意埋下的缺陷"
            reply = f"【工程师提交代码 V1】:\n```python\n{code}\n```"
        else:
            code = "def add(a, b):\n    return a + b  # 已根据反馈修复"
            reply = f"【工程师提交代码 V2】:\n```python\n{code}\n```"

        return ChatResponse(
            content=[TextBlock(type="text", text=reply)],
            is_last=True,
            usage=ChatUsage(input_tokens=50, output_tokens=30, time=0.02),
        )


class MockVerifierModel(ChatModelBase):
    """模拟质检验收者智能体模型。"""

    def __init__(self) -> None:
        super().__init__(
            credential=OpenAICredential(api_key="mock-key"),
            model="mock-verifier",
            parameters=DummyParams(),
        )
        self.formatter = OpenAIChatFormatter()

    async def __call__(self, messages: list[Msg], **kwargs: Any) -> ChatResponse:
        last_submission = ""
        for m in reversed(messages):
            if m.role == "user":
                txt = m.get_text_content()
                if txt:
                    last_submission = txt
                    break

        if "a - b" in last_submission:
            verdict = "【验收失败 REJECT】测试用例 add(1, 2) != 3，实现存在计算符号错误，请修复。"
        else:
            verdict = "【验收通过 PASS】全部自动化单测通过，准予合并！"

        return ChatResponse(
            content=[TextBlock(type="text", text=verdict)],
            is_last=True,
            usage=ChatUsage(input_tokens=60, output_tokens=25, time=0.02),
        )


class DeterministicGoalPipeline(PipelineProtocol):
    """遵循 PipelineProtocol 的双智能体闭环流水线。

    【输入数据格式 (Input Format)】:
    Msg(content=[TextBlock(text="实现一个加法函数并通过单元测试")])

    【数据演变步骤 (Transformation Pipeline)】:
    Round 1: Executor 产出 V1 代码 -> Verifier 运行单测发现缺陷 -> 发送打回反馈
    Round 2: Executor 接收打回建议生成 V2 代码 -> Verifier 判定 PASS -> 闭环完成

    【输出数据格式 (Output Format)】:
    Msg(content=[TextBlock(text="【最终合并】代码 V2 与验证报告: 全部自动化单测通过")])
    """

    def __init__(self, executor: Agent, verifier: Agent, max_retries: int = 3) -> None:
        self.executor = executor
        self.verifier = verifier
        self.max_retries = max_retries

    async def __call__(self, msg: Msg) -> Msg:
        current_input = msg
        for attempt in range(1, self.max_retries + 1):
            print(f"\n--- [GoalPipeline] 第 {attempt} 轮推进 ---")

            exec_reply = await self.executor.reply(current_input)
            print(f"  {self.executor.name}: {exec_reply.get_text_content().splitlines()[0]}")

            verify_input = Msg(
                name="user",
                role="user",
                content=exec_reply.content,
            )
            verify_reply = await self.verifier.reply(verify_input)
            verify_text = verify_reply.get_text_content()
            print(f"  {self.verifier.name}: {verify_text}")

            if "PASS" in verify_text:
                print(f"\n[GoalPipeline 达成目标] 任务在第 {attempt} 轮通过质量红线验收！")
                return verify_reply

            current_input = Msg(
                name="verifier_feedback",
                role="user",
                content=[TextBlock(type="text", text=f"质检未通过，原因：{verify_text}，请重新修改并提交。")],
            )

        raise RuntimeError("超过最大重试次数，流水线未达成目标")


async def main() -> None:
    print("=" * 70)
    print("[MULTI-AGENT] 多智能体协同 (Agent Team & GoalPipeline) 实战")
    print("=" * 70)

    # 1. 组装专业智能体角色
    coder = Agent(
        name="CoderAgent",
        system_prompt="你是一位 Python 软件工程师，负责实现业务逻辑。",
        model=MockExecutorModel(),
    )

    tester = Agent(
        name="QAAgent",
        system_prompt="你是一位严苛的 QA 测试专家，负责运行单测并决定是否 PASS。",
        model=MockVerifierModel(),
    )

    # 2. 装配 GoalPipeline 验收闭环
    pipeline = DeterministicGoalPipeline(executor=coder, verifier=tester, max_retries=3)

    # 3. 触发目标推进
    initial_goal = Msg(name="user", role="user", content=[TextBlock(type="text", text="请实现一个高可靠的 add(a, b) 函数")])
    final_result = await pipeline(initial_goal)

    print("\n" + "=" * 70)
    print("[OUTPUT] 流水线最终交付物:")
    print(f"  交付状态: 成功验收")
    print(f"  验收评价: {final_result.get_text_content()}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
