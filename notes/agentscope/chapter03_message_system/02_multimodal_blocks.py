"""AgentScope 1.0 ContentBlock 多模态与工具调用复合消息 Demo

知识点：
1. TextBlock 与 ImageBlock 图文混排消息构造
2. ThinkingBlock 记录大模型深度思考过程 (CoT)
3. ToolUseBlock 与 ToolResultBlock 规范工具调用交互
4. has_content_blocks() 与 get_content_blocks() 的用法
"""

from agentscope.message import (
    ImageBlock,
    Msg,
    TextBlock,
    ThinkingBlock,
    ToolResultBlock,
    ToolUseBlock,
    URLSource,
)


def demo_multimodal_blocks() -> None:
    print("=== 演示 2：ContentBlock 复合块与多模态消息 ===")

    # 1. 构造带思考过程 (Thinking) + 工具调用 (ToolUse) 的 Agent 响应
    thought_block = ThinkingBlock(
        thought="用户询问杭州今日天气，我需要先调用查询天气的预报工具，再组织回复。"
    )

    tool_use_block = ToolUseBlock(
        id="call_weather_001",
        name="get_weather",
        input={"city": "Hangzhou"}
    )

    agent_response_msg = Msg(
        name="WeatherAgent",
        role="assistant",
        content=[thought_block, tool_use_block]
    )

    print(">>> 智能体生成的思考与调用消息：")
    print(f"是否包含 ContentBlock: {agent_response_msg.has_content_blocks()}")
    print(f"ContentBlock 数量: {len(agent_response_msg.get_content_blocks())}")
    for idx, block in enumerate(agent_response_msg.get_content_blocks()):
        print(f"  [Block #{idx}] 类型: {type(block).__name__} 内容: {block}")

    # 2. 构造工具执行返回消息 (ToolResult)
    tool_result_block = ToolResultBlock(
        id="call_weather_001",
        name="get_weather",
        output="杭州今日晴天，气温 18°C ~ 26°C，适宜出行。"
    )

    tool_return_msg = Msg(
        name="SystemToolEnv",
        role="user",
        content=[tool_result_block]
    )

    print("\n>>> 工具环境反馈结果消息：")
    print(tool_return_msg.to_dict())

    # 3. 构造多模态图文混排消息 (Text + Image)
    multimodal_msg = Msg(
        name="User",
        role="user",
        content=[
            TextBlock(text="请分析这张系统架构图是否存在单点故障："),
            ImageBlock(source=URLSource(url="https://example.com/system-architecture.png")),
        ]
    )

    print("\n>>> 多模态图文输入消息结构：")
    print(multimodal_msg.to_dict())


if __name__ == "__main__":
    demo_multimodal_blocks()
