"""AgentScope 1.0 MultiAgentFormatter 多智能体消息格式化转译 Demo

知识点：
1. 为什么需要 Formatter：标准大模型接口只支持 system/user/assistant，无法直接区分多 Agent 名称
2. OpenAIMultiAgentFormatter 如何自动将多角色历史压缩并封装进 <history> 标签
3. 比较单智能体格式化与多智能体格式化输出差异
"""

import asyncio

from agentscope.formatter import OpenAIChatFormatter, OpenAIMultiAgentFormatter
from agentscope.message import Msg


async def demo_formatter_mapping() -> None:
    print("=== 演示：MultiAgentFormatter 角色映射与转译机制 ===")

    # 1. 构造一段包含多个 Agent（Alice, Bob, Carol）的讨论历史
    conversation_history = [
        Msg(name="SystemGuide", role="system", content="这是一个技术评审会议室，目标是讨论技术选型。"),
        Msg(name="Alice", role="user", content="方案 A 建议采用 Python + FastAPI，开发速度极快。"),
        Msg(name="Bob", role="user", content="但是方案 B 建议采用 Go，并发吞吐表现更好。"),
        Msg(name="Carol", role="user", content="我们当前的业务瓶颈在 I/O 和数据库，Python 足够应付。"),
    ]

    print(f">>> 原始消息序列包含 {len(conversation_history)} 条 Msg 对象。")

    # 2. 传统单对话格式化器
    single_formatter = OpenAIChatFormatter()
    single_payload = await single_formatter.format(conversation_history)

    print("\n--- 1. 普通 OpenAIChatFormatter 输出片段 ---")
    print(f"条目总数: {len(single_payload)}")
    for i, item in enumerate(single_payload[:2]):
        print(f"[{i}] role={item.get('role')}, content={item.get('content')}")

    # 3. 多智能体多角色格式化器
    multi_formatter = OpenAIMultiAgentFormatter()
    multi_payload = await multi_formatter.format(conversation_history)

    print("\n--- 2. OpenAIMultiAgentFormatter 输出结构 ---")
    print(f"多角色合并后的条目总数: {len(multi_payload)}")
    for idx, item in enumerate(multi_payload):
        print(f"\n[Payload #{idx}] role = {item['role']}")
        for block in item.get("content", []):
            print("--- Block Text 开始 ---")
            print(block.get("text", ""))
            print("--- Block Text 结束 ---")

    print("\n>>> 总结解析：")
    print(">>> MultiAgentFormatter 会智能将 Alice/Bob/Carol 的发言聚合到 <history> 历史标签中，")
    print(">>> 并在每句话前注入 'Name: ' 标识，使模型既符合 OpenAI 接口约束，又能准确区分发言主体！")


if __name__ == "__main__":
    asyncio.run(demo_formatter_mapping())
