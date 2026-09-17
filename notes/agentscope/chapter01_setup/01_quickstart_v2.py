# -*- coding: utf-8 -*-
"""AgentScope 2.0 极速起步与核心生命周期实战。

本脚本演示：
1. AgentScope 2.0 的去单例化直接实例化模式（对比 1.x 的 agentscope.init 淘汰模式）。
2. 构建一个具备系统命令审查与文件检查能力的现代 Agent。
3. 详细展示从原始用户请求、到内部包装为 Msg、模型生成到最终结构化响应的完整数据流。
"""

from __future__ import annotations

import asyncio
import os
import sys
from typing import Any
from pydantic import BaseModel

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import agentscope
from agentscope.agent import Agent
from agentscope.credential import OpenAICredential
from agentscope.formatter import OpenAIChatFormatter
from agentscope.message import Msg, TextBlock
from agentscope.model import ChatModelBase, ChatResponse, ChatUsage
from agentscope.tool import Toolkit, Read, Glob


class DummyParams(BaseModel):
    pass


class DeterministicQuickstartModel(ChatModelBase):
    """用于无网络/无 API 密钥环境下的确定性本地响应模型。

    【输入数据格式 (Input Format)】:
    List[Msg]: 消息历史列表，如:
    [
        Msg(name="system", role="system", content=[TextBlock(type="text", text="系统提示词...")]),
        Msg(name="user", role="user", content=[TextBlock(type="text", text="你好，请介绍你自己")])
    ]

    【数据演变步骤 (Transformation Pipeline)】:
    Step 1: 提取最后一轮 user 消息中的文本内容: query = last_msg.get_text_content()
    Step 2: 注入确定性业务响应模板: reply_text = f"【AgentScope 2.0 响应】..."
    Step 3: 包装为标准 ChatResponse，附带 TextBlock 与 Token 统计

    【输出数据格式 (Output Format)】:
    ChatResponse(
        content=[TextBlock(type="text", text="我是基于 AgentScope 2.0 架构构建的助手...")],
        is_last=True,
        usage=ChatUsage(input_tokens=35, output_tokens=42, time=0.02)
    )
    """

    def __init__(self) -> None:
        super().__init__(
            credential=OpenAICredential(api_key="mock-key"),
            model="deterministic-quickstart-v2",
            parameters=DummyParams(),
        )
        self.formatter = OpenAIChatFormatter()

    async def __call__(self, messages: list[Msg], **kwargs: Any) -> ChatResponse:
        user_text = ""
        for m in reversed(messages):
            if m.role == "user":
                t = m.get_text_content()
                if t:
                    user_text = t
                    break

        reply_text = (
            f"【AgentScope 2.0 响应】你好！我收到了你的请求: '{user_text}'。\n"
            "在 AgentScope 2.0 中，已彻底移除 1.x 的全局单例 agentscope.init()，"
            "所有能力均通过强类型的 Agent、Toolkit 与 Workspace 进行组合。"
        )
        return ChatResponse(
            content=[TextBlock(type="text", text=reply_text)],
            is_last=True,
            usage=ChatUsage(
                input_tokens=len(user_text) + 20,
                output_tokens=len(reply_text),
                time=0.02,
            ),
        )


async def main() -> None:
    print("=" * 70)
    print(f"[INIT] AgentScope 运行环境自检: agentscope v{agentscope.__version__} (Python {sys.version.split()[0]})")
    print("=" * 70)

    # 1. 组装现代工具箱 (Toolkit)
    toolkit = Toolkit()
    await toolkit.add_tool(Read())
    await toolkit.add_tool(Glob())
    schemas = await toolkit.get_tool_schemas()
    print(f"\n[1. 工具集装配成功] 已挂载内置工具: {[s.get('function', {}).get('name') for s in schemas]}")

    # 2. 准备模型 (优先使用环境变量凭证，缺失则使用确定性 Fake 模型)
    dashscope_key = os.getenv("DASHSCOPE_API_KEY")
    if dashscope_key:
        from agentscope.credential import DashScopeCredential
        from agentscope.model import DashScopeChatModel

        model = DashScopeChatModel(
            credential=DashScopeCredential(api_key=dashscope_key),
            model="qwen3.5-plus",
        )
        print("[2. 模型加载] 使用通义千问云端模型: Qwen3.5-Plus")
    else:
        model = DeterministicQuickstartModel()
        print("[2. 模型加载] 未检测到 DASHSCOPE_API_KEY，启用本地确定性模型进行零成本教学验证")

    # 3. 去单例化实例化 Agent (对比 1.x：不再调用 agentscope.init)
    agent = Agent(
        name="Friday",
        system_prompt="你是由 AgentScope 2.0 驱动的智能工程助手，回答简练精准。",
        model=model,
        toolkit=toolkit,
    )

    # 4. 准备用户输入数据 (以结构化 Msg 包装输入)
    raw_user_input = "请问当前系统的架构优势是什么？"
    user_msg = Msg(
        name="user",
        role="user",
        content=[TextBlock(type="text", text=raw_user_input)],
    )
    print(f"\n[3. 接收用户输入 (User Msg)]: \"{raw_user_input}\"")

    # 5. 触发 Agent 思考与回复
    print("\n[4. 触发智能体推理循环 (ReAct Loop)]...")
    response_msg: Msg = await agent.reply(user_msg)

    # 6. 展示输出数据结构 (LangChain 风格数据格式对比)
    print("\n" + "=" * 70)
    print("[OUTPUT] 输出数据结构透视 (Output Schema & Value):")
    print(f"  - 发送者 (Sender) : {response_msg.name}")
    print(f"  - 角色 (Role)     : {response_msg.role}")
    print(f"  - 块数量 (Blocks) : {len(response_msg.content)}")
    print(f"  - 核心文本内容    :\n\"{response_msg.get_text_content()}\"")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
