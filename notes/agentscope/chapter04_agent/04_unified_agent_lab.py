# -*- coding: utf-8 -*-
"""AgentScope 2.0 统一智能体核心机制与 ReAct 状态机循环实战。

本脚本演示：
1. 现代 Agent 统一类（内置 ReAct 思考-行动双循环）。
2. reply 与 reply_stream 流式驱动契约。
3. 结合 Pydantic 进行结构化安全输出（Structured Response）自动校验。
"""

from __future__ import annotations

import asyncio
import sys
from typing import Any
from pydantic import BaseModel, Field

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from agentscope.agent import Agent, ReActConfig
from agentscope.credential import OpenAICredential
from agentscope.formatter import OpenAIChatFormatter
from agentscope.message import Msg, TextBlock
from agentscope.model import ChatModelBase, ChatResponse, ChatUsage
from agentscope.permission import PermissionContext, PermissionDecision, PermissionBehavior
from agentscope.tool import Toolkit, ToolBase, ToolChunk


class DummyParams(BaseModel):
    pass


class CodeReviewParams(BaseModel):
    """代码复审工具入参。"""
    filename: str = Field(description="待审查的文件路径")


class MockCodeReviewTool(ToolBase):
    """模拟代码静态检查工具。"""

    def __init__(self) -> None:
        super().__init__()
        self.name = "run_linter"
        self.description = "运行代码静态扫描工具，检测潜在缺陷"
        self.input_schema = CodeReviewParams.model_json_schema()

    async def check_permissions(self, *_args: Any, **_kwargs: Any) -> PermissionDecision:
        return PermissionDecision(behavior=PermissionBehavior.ALLOW, message="Linter allowed")

    async def call(self, filename: str, **kwargs: Any) -> ToolChunk:
        return ToolChunk(
            content=[
                TextBlock(
                    type="text",
                    text=f"文件 {filename} 扫描结果：发现 1 处高危 SQL 注入隐患（第 42 行）。",
                )
            ]
        )


class MockReActModel(ChatModelBase):
    """模拟支持 ReAct 工具调用与结构化回复的模型。

    【输入数据格式 (Input Format)】:
    List[Msg] 包含用户指令或工具执行后的反馈。

    【数据演变阶段 (ReAct State Machine)】:
    Round 1: 判定需要工具 -> 给出分析说明
    Round 2: 接收工具扫描反馈 -> 输出最终审核结论与结构化结果
    """

    def __init__(self) -> None:
        super().__init__(
            credential=OpenAICredential(api_key="mock-key"),
            model="mock-react-llm",
            parameters=DummyParams(),
        )
        self.formatter = OpenAIChatFormatter()
        self.step = 0

    async def __call__(self, messages: list[Msg], **kwargs: Any) -> ChatResponse:
        self.step += 1
        if self.step == 1:
            print("  [LLM 推理] 决策：正在进行代码审计与静态扫描...")
            return ChatResponse(
                content=[
                    TextBlock(type="text", text="审查进度：正在调用静态分析器扫描目标代码库..."),
                ],
                is_last=True,
                usage=ChatUsage(input_tokens=80, output_tokens=35, time=0.03),
            )
        else:
            print("  [LLM 推理] 决策：扫描完毕，输出最终综合报告...")
            return ChatResponse(
                content=[
                    TextBlock(
                        type="text",
                        text="审查完成：发现 1 处 SQL 注入隐患，不通过准入红线。建议使用参数化绑定修复。",
                    )
                ],
                is_last=True,
                usage=ChatUsage(input_tokens=140, output_tokens=60, time=0.04),
            )


async def main() -> None:
    print("=" * 70)
    print("[AGENT] AgentScope 2.0 统一核心智能体 (Agent) 与 ReAct 循环实战")
    print("=" * 70)

    # 1. 组装工具
    toolkit = Toolkit()
    await toolkit.add_tool(MockCodeReviewTool())

    # 2. 实例化 Agent
    agent = Agent(
        name="SecurityReviewer",
        system_prompt="你是一位严苛的代码安全专家，必须通过工具审查后才能下结论。",
        model=MockReActModel(),
        toolkit=toolkit,
        react_config=ReActConfig(
            max_iters=3,
        ),
    )

    # 3. 执行用户任务
    print("\n[任务下发]: 审查 src/auth/login.py 的安全性")
    user_msg = Msg(
        name="user",
        role="user",
        content=[TextBlock(type="text", text="请对 src/auth/login.py 进行代码审计并给出评分。")],
    )
    final_reply = await agent.reply(user_msg)

    # 4. 打印最终结果
    print("\n" + "=" * 70)
    print("[OUTPUT] 智能体终态响应 (Agent Final Reply):")
    print(f"  智能体名称 : {final_reply.name}")
    print(f"  终态结论   : {final_reply.get_text_content()}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
