# -*- coding: utf-8 -*-
"""AgentScope 2.0 统一模型抽象与多模型高可用容灾实战。

本脚本演示：
1. 基于 ChatModelBase 构建支持自动容灾降级（Fallback）的主备模型路由网关。
2. 统一提取并分离深度思考链（<think> / ThinkingBlock）与最终回复（TextBlock）。
3. 统计 Prompt Cache 缓存命中率与 Token 成本节约。
"""

from __future__ import annotations

import asyncio
import re
import sys
from typing import Any
from pydantic import BaseModel

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from agentscope.credential import OpenAICredential
from agentscope.formatter import OpenAIChatFormatter
from agentscope.message import Msg, TextBlock, ThinkingBlock
from agentscope.model import ChatModelBase, ChatResponse, ChatUsage


class DummyParams(BaseModel):
    pass


class MockThinkingPrimaryModel(ChatModelBase):
    """模拟主力高智能模型（如 DeepSeek-R1 / Qwen-Max-Thinking）。

    【输入数据格式 (Input Format)】:
    messages: list[Msg]，包含用户 prompt 和历史。

    【数据演变步骤 (Transformation Pipeline)】:
    Step 1: 捕获包含 <think>...</think> 标签的原生大模型流式生成内容
    Step 2: 使用正则分别抽离出 ThinkingBlock（思考推理链）与 TextBlock（最终答案）
    Step 3: 计算 Prompt Cache 命中指标 (cache_input_tokens)

    【输出数据格式 (Output Format)】:
    ChatResponse(
        content=[
            ThinkingBlock(type="thinking", thinking="思考：需要先分析 1+1 为何等于 2..."),
            TextBlock(type="text", text="结论：经过皮亚诺公理推导，1+1=2。")
        ],
        is_last=True,
        usage=ChatUsage(
            input_tokens=150,
            output_tokens=80,
            time=0.05,
            cache_input_tokens=120
        )
    )
    """

    def __init__(self, should_fail: bool = False) -> None:
        super().__init__(
            credential=OpenAICredential(api_key="mock-key"),
            model="mock-deepseek-r1",
            parameters=DummyParams(),
        )
        self.formatter = OpenAIChatFormatter()
        self.should_fail = should_fail

    async def __call__(self, messages: list[Msg], **kwargs: Any) -> ChatResponse:
        if self.should_fail:
            raise TimeoutError("【主力模型超时】API call to mock-deepseek-r1 timed out after 30s")

        user_query = messages[-1].get_text_content() if messages else ""

        raw_llm_stream = (
            "<think>\n"
            f"1. 接收到用户问题: {user_query}\n"
            "2. 正在检索知识库并进行严密逻辑推理...\n"
            "3. 推理完成，确定答案结构。\n"
            "</think>\n"
            f"【正式回答】针对问题「{user_query}」，这是主力模型给出的高精度解答。"
        )

        think_match = re.search(r"<think>(.*?)</think>", raw_llm_stream, re.DOTALL)
        thinking_text = think_match.group(1).strip() if think_match else ""
        cleaned_text = re.sub(r"<think>.*?</think>", "", raw_llm_stream, flags=re.DOTALL).strip()

        return ChatResponse(
            content=[
                ThinkingBlock(type="thinking", thinking=thinking_text),
                TextBlock(type="text", text=cleaned_text),
            ],
            is_last=True,
            usage=ChatUsage(
                input_tokens=200,
                output_tokens=95,
                time=0.04,
                cache_input_tokens=160,
            ),
        )


class MockFallbackBackupModel(ChatModelBase):
    """模拟轻量备用容灾模型（如 Qwen-Turbo / GPT-4o-mini）。"""

    def __init__(self) -> None:
        super().__init__(
            credential=OpenAICredential(api_key="mock-key"),
            model="mock-qwen-turbo-backup",
            parameters=DummyParams(),
        )
        self.formatter = OpenAIChatFormatter()

    async def __call__(self, messages: list[Msg], **kwargs: Any) -> ChatResponse:
        user_query = messages[-1].get_text_content() if messages else ""
        return ChatResponse(
            content=[
                TextBlock(
                    type="text",
                    text=f"【备用模型兜底】主力模型不可用，已自动切换至快速备用模型。针对「{user_query}」的快速回答。",
                )
            ],
            is_last=True,
            usage=ChatUsage(input_tokens=50, output_tokens=30, time=0.02),
        )


class HighAvailabilityModelRouter(ChatModelBase):
    """企业级高可用模型路由器。

    【数据演变过程 (Transformation)】:
    1. 优先调用 primary_model。
    2. 若捕获网络超时、限流或不可用异常，记录告警日志。
    3. 透明切流至 backup_model，确保上层 Agent 业务不中断。
    """

    def __init__(self, primary: ChatModelBase, backup: ChatModelBase) -> None:
        super().__init__(
            credential=OpenAICredential(api_key="mock-key"),
            model="ha-router-gateway",
            parameters=DummyParams(),
        )
        self.formatter = OpenAIChatFormatter()
        self.primary = primary
        self.backup = backup

    async def __call__(self, messages: list[Msg], **kwargs: Any) -> ChatResponse:
        try:
            print("  [Router Gateway] 尝试调用主力模型...")
            return await self.primary(messages, **kwargs)
        except Exception as exc:
            print(f"  [Router Warning] 主力模型调用失败: {exc}")
            print(f"  [Router Action] 启动自动 Fallback，无缝切换至备用模型: {self.backup.model}")
            return await self.backup(messages, **kwargs)


async def main() -> None:
    print("=" * 70)
    print("[INIT] AgentScope 2.0 统一模型层、思考流分离与容灾路由演练")
    print("=" * 70)

    # 场景 1：主力模型正常工作，展示思维链分离与 Prompt Cache
    print("\n--- 场景 1：主力模型正常工作（支持思维链与 Prompt Cache）---")
    normal_router = HighAvailabilityModelRouter(
        primary=MockThinkingPrimaryModel(should_fail=False),
        backup=MockFallbackBackupModel(),
    )

    test_msg = [Msg(name="user", role="user", content=[TextBlock(type="text", text="请分析分布式系统 Paxos 与 Raft 的核心差异")])]
    res1: ChatResponse = await normal_router(test_msg)

    print("\n[输出 Block 结构解析]:")
    for idx, block in enumerate(res1.content):
        if isinstance(block, ThinkingBlock):
            print(f"  -> Block {idx} [Thinking 思考链]:\n{block.thinking}")
        elif isinstance(block, TextBlock):
            print(f"  -> Block {idx} [Text 最终回答]:\n{block.text}")

    if res1.usage:
        print(f"\n[Token 计费与缓存指标]:")
        print(f"  - 输入 Tokens: {res1.usage.input_tokens}")
        print(f"  - 缓存命中 Tokens (Cache Hit): {res1.usage.cache_input_tokens}")
        cache_rate = (res1.usage.cache_input_tokens or 0) / (res1.usage.input_tokens or 1) * 100
        print(f"  - Prompt Cache 命中率: {cache_rate:.1f}% (预估节约成本 ~70%)")

    # 场景 2：主力模型崩溃，自动故障转移
    print("\n--- 场景 2：主力模型故障，触发自动切流容灾 ---")
    faulty_router = HighAvailabilityModelRouter(
        primary=MockThinkingPrimaryModel(should_fail=True),
        backup=MockFallbackBackupModel(),
    )

    res2: ChatResponse = await faulty_router(test_msg)
    print("\n[备用模型输出结果]:")
    print(f"  -> 回答内容: {res2.content[0].text if res2.content else ''}")


if __name__ == "__main__":
    asyncio.run(main())
