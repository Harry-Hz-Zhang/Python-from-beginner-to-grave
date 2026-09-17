# -*- coding: utf-8 -*-
"""AgentScope 2.0 块化消息体系与类型化事件总线实战。

本脚本演示：
1. 构造包含 TextBlock, ThinkingBlock, ToolCallBlock, ToolResultBlock, DataBlock 的复合消息。
2. 构建事件分发中枢，模拟前端 SSE/WebSocket 订阅并流式渲染打字机效果。
3. 块化消息的 JSON 序列化与逆序列化（恢复会话快照）。
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from agentscope.event import (
    EventBase,
    ReplyEndEvent,
    ReplyEndReason,
    ReplyStartEvent,
    TextBlockDeltaEvent,
    ThinkingBlockDeltaEvent,
    ToolCallEndEvent,
    ToolCallStartEvent,
)
from agentscope.message import (
    AssistantMsg,
    Msg,
    TextBlock,
    ThinkingBlock,
    ToolCallBlock,
    ToolResultBlock,
    URLSource,
    DataBlock,
)


class MockEventStreamEmitter:
    """模拟 AgentScope 2.0 底层事件发射器。

    【输入数据格式 (Input Format)】:
    user_query: "请帮我查看本周广州天气并生成气温走势图"

    【数据演变步骤 (Event Pipeline)】:
    Step 1: 发射 ReplyStartEvent 声明会话开始
    Step 2: 逐 Token 发射 ThinkingBlockDeltaEvent 驱动前端呈现思考气泡
    Step 3: 发射 ToolCallStartEvent / ToolCallEndEvent 呈现工具执行中间态
    Step 4: 逐 Token 发射 TextBlockDeltaEvent 呈现自然语言流式打字效果
    Step 5: 发射 ReplyEndEvent 标记本轮状态机收敛完毕
    """

    @classmethod
    async def stream_agent_execution(cls, user_query: str):
        session_id = "sess_demo_001"
        reply_id = "reply_msg_001"

        yield ReplyStartEvent(session_id=session_id, reply_id=reply_id, name="WeatherAgent", role="assistant")
        await asyncio.sleep(0.04)

        thinking_chunks = [
            "思考：用户需要广州本周天气...",
            "需要调用天气服务 API 查询气温...",
            "已获取数据，正在整理排版...",
        ]
        for chunk in thinking_chunks:
            yield ThinkingBlockDeltaEvent(reply_id=reply_id, block_id="b0", delta=chunk + "\n")
            await asyncio.sleep(0.03)

        call_id = "call_weather_gz_001"
        yield ToolCallStartEvent(
            reply_id=reply_id,
            tool_call_id=call_id,
            tool_call_name="get_weather_forecast",
        )
        await asyncio.sleep(0.04)
        yield ToolCallEndEvent(
            reply_id=reply_id,
            tool_call_id=call_id,
        )
        await asyncio.sleep(0.04)

        text_tokens = [
            "广州本周天气概况：",
            "周一至周三多云，气温 22℃~28℃；",
            "周四有中雨，出门请备好雨具；",
            "周末天气转晴，适宜户外活动！",
        ]
        for token in text_tokens:
            yield TextBlockDeltaEvent(reply_id=reply_id, block_id="b1", delta=token + "\n")
            await asyncio.sleep(0.03)

        yield ReplyEndEvent(session_id=session_id, reply_id=reply_id, finished_reason="completed")


class FrontendConsoleSubscriber:
    """模拟终端/前端事件订阅者，针对不同类型化事件进行独立视觉渲染。"""

    @classmethod
    def handle_event(cls, event: EventBase) -> None:
        if isinstance(event, ReplyStartEvent):
            print(f" [UI] 智能体 {event.name} 已就绪，开始思考...")
        elif isinstance(event, ThinkingBlockDeltaEvent):
            print(f"   [Thinking 思考增量]: {event.delta.strip()}")
        elif isinstance(event, ToolCallStartEvent):
            print(f"   [ToolCall 发起]: 准备执行工具 -> {event.tool_call_name} (ID: {event.tool_call_id})")
        elif isinstance(event, ToolCallEndEvent):
            print(f"   [ToolCall 结束]: 工具执行完毕 (ID: {event.tool_call_id})")
        elif isinstance(event, TextBlockDeltaEvent):
            print(f"   [Text 流式输出]: {event.delta.strip()}")
        elif isinstance(event, ReplyEndEvent):
            print(f" [UI] 智能体生成完成，原因: {event.finished_reason}\n")


async def main() -> None:
    print("=" * 70)
    print("[EVENT] AgentScope 2.0 块化消息与类型化事件流实战")
    print("=" * 70)

    # 1. 演练事件总线流式处理
    print("\n[第一部分：实时事件流 (Event Stream) 分发演示]")
    user_prompt = "请帮我查看本周广州天气并生成气温走势图"
    async for event in MockEventStreamEmitter.stream_agent_execution(user_prompt):
        FrontendConsoleSubscriber.handle_event(event)

    # 2. 演练复合 AssistantMsg 构建
    print("=" * 70)
    print("[第二部分：复合 Block 消息模型构建与持久化]")
    composite_msg = Msg(
        name="Friday",
        role="assistant",
        content=[
            ThinkingBlock(type="thinking", thinking="分析完成，准备向用户呈现广州气温图表。"),
            ToolCallBlock(
                type="tool_call",
                id="call_weather_gz_001",
                name="get_weather_forecast",
                input=json.dumps({"city": "Guangzhou", "days": 7}),
            ),
            ToolResultBlock(
                type="tool_result",
                id="call_weather_gz_001",
                name="get_weather_forecast",
                output=[TextBlock(type="text", text="广州：多云转晴，气温 22-28度")],
            ),
            TextBlock(type="text", text="广州本周气温适宜，附气温走势图："),
            DataBlock(
                type="data",
                source=URLSource(
                    type="url",
                    url="https://assets.agentscope.io/demo/weather_gz.png",
                    media_type="image/png",
                ),
            ),
        ],
    )

    # 3. 序列化为 JSON 规范 (供数据库存储或跨网络传递，基于 Pydantic v2 model_dump)
    serialized = composite_msg.model_dump(mode="json")
    print("\n[SERIALIZATION] 序列化后的 JSON 结构 (LangChain 风格数据格式透视):")
    print(json.dumps(serialized, indent=2, ensure_ascii=False))

    # 4. 逆序列化还原 (基于 Pydantic v2 model_validate)
    restored_msg = Msg.model_validate(serialized)
    print(f"\n[DESERIALIZATION] 还原消息发送方: {restored_msg.name}, 块总数: {len(restored_msg.content)}")


if __name__ == "__main__":
    asyncio.run(main())
