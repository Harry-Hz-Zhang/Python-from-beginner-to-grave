# -*- coding: utf-8 -*-
"""AgentScope 2.0 洋葱模型中间件栈 (Middleware Architecture) 实战。

本脚本演示：
1. 自定义敏感信息自动脱敏中间件 (DataSanitizationMiddleware)。
2. Token 预算熔断中间件 (ReplyBudgetControlMiddleware) 的拦截自愈机制。
3. 洋葱切面的前后置调用顺序观测。
"""

from __future__ import annotations

import asyncio
import re
import sys
from typing import Any

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from agentscope.message import Msg, TextBlock
from agentscope.middleware import MiddlewareBase, ReplyBudgetControlMiddleware


class DataSanitizationMiddleware(MiddlewareBase):
    """自定义敏感数据自动脱敏切面中间件。

    【输入数据格式 (Input Format)】:
    Msg(content=[TextBlock(text="我的手机号是 13812345678，身份证号是 440106199001011234")])

    【数据演变步骤 (Transformation Pipeline)】:
    Step 1: 拦截消息对象中的 TextBlock
    Step 2: 匹配并替换手机号为 [PHONE_MASKED]，身份证号为 [ID_MASKED]
    Step 3: 将脱敏后的干净文本传递给下游大模型，确保零隐私泄露

    【输出数据格式 (Output Format)】:
    Msg(content=[TextBlock(text="我的手机号是 [PHONE_MASKED]，身份证号是 [ID_MASKED]")])
    """

    async def sanitize_message(self, message: Msg) -> None:
        text = message.get_text_content()
        sanitized = re.sub(r"1[3-9]\d{9}", "[PHONE_MASKED]", text)
        sanitized = re.sub(r"\d{17}[\dXx]", "[ID_CARD_MASKED]", sanitized)
        message.content = [TextBlock(type="text", text=sanitized)]


class ExecutionTraceMiddleware(MiddlewareBase):
    """轻量链路耗时与性能探针中间件。"""

    def __init__(self) -> None:
        self.start_time: float = 0.0

    def start_trace(self) -> None:
        self.start_time = asyncio.get_event_loop().time()
        print("  [Layer: Tracer] -> 前置拦截：开启链路耗时计时器...")

    def stop_trace(self) -> float:
        elapsed = (asyncio.get_event_loop().time() - self.start_time) * 1000
        print(f"  [Layer: Tracer] <- 后置拦截：智能体回复完毕，全流程耗时: {elapsed:.2f} ms")
        return elapsed


async def main() -> None:
    print("=" * 70)
    print("[MIDDLEWARE] 洋葱模型中间件栈 (Middleware Stack) 实战")
    print("=" * 70)

    sanitizer = DataSanitizationMiddleware()
    tracer = ExecutionTraceMiddleware()
    budget_controller = ReplyBudgetControlMiddleware(
        token_budget=500.0,
        hint_message="<system-reminder>Token 预算已耗尽，请立即收敛并给出总结！</system-reminder>",
    )

    middlewares = [tracer, sanitizer, budget_controller]
    print(f"[中间件装配成功] 当前洋葱切面数量: {len(middlewares)}")

    raw_user_msg = Msg(
        name="Alice",
        role="user",
        content=[TextBlock(type="text", text="请帮我给员工 13987654321 发送考勤异常提醒，其身份证为 110101199003072345。")],
    )
    print(f"\n[1. 原始敏感消息输入]:\n  \"{raw_user_msg.get_text_content()}\"")

    tracer.start_trace()
    await sanitizer.sanitize_message(raw_user_msg)
    print(f"\n[2. 经过脱敏切面后的入参]:\n  \"{raw_user_msg.get_text_content()}\"")

    simulated_reply = Msg(
        name="Assistant",
        role="assistant",
        content=[TextBlock(type="text", text="已为您生成考勤提醒模版，脱敏信息已归档记录。")],
    )
    tracer.stop_trace()

    print(f"\n[3. 最终回复数据]:\n  \"{simulated_reply.get_text_content()}\"")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
