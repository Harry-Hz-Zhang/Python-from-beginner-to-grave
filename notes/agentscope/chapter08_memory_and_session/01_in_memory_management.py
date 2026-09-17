"""AgentScope 1.0 InMemoryMemory 内存工作记忆 Demo

知识点：
1. InMemoryMemory 的异步消息追加 (await mem.add) 与读取 (await mem.get_memory)
2. 记忆容量查看 (await mem.size()) 与状态字典导出 (mem.state_dict())
3. 记忆标签标记与定向清理 (delete_by_mark)
4. 模拟滑动窗口限制记忆长度
"""

import asyncio

from agentscope.memory import InMemoryMemory
from agentscope.message import Msg


async def demo_in_memory_management() -> None:
    print("=== 演示 1：InMemoryMemory 内存工作记忆操作 ===")

    # 1. 实例化工作记忆管理器
    memory = InMemoryMemory()

    # 2. 存入多轮对话消息
    m1 = Msg(name="User", role="user", content="你好，我想了解一下 Python 异步编程。")
    m2 = Msg(name="Assistant", role="assistant", content="Python 异步编程基于 asyncio 事件循环与协程 (coroutine)。")
    m3 = Msg(name="User", role="user", content="那 gather 和 TaskGroup 有什么区别？")

    await memory.add(m1)
    await memory.add(m2)
    await memory.add(m3)

    print(f">>> 当前记忆库消息条数: {await memory.size()}")

    # 3. 提取所有历史消息
    all_msgs = await memory.get_memory()
    print("\n>>> 当前存储的历史上下文：")
    for i, msg in enumerate(all_msgs):
        print(f"  [{i + 1}] {msg.name} ({msg.role}): {msg.content}")

    # 4. 导出状态字典 (State Dict)
    state = memory.state_dict()
    print(f"\n>>> 导出内存状态快照，包含 key: {list(state.keys())}")

    # 5. 模拟窗口修剪：保留最近 2 条消息
    print("\n>>> 模拟滑动窗口修剪（只保留最近 2 轮上下文）：")
    while await memory.size() > 2:
        current_msgs = await memory.get_memory()
        oldest_msg_id = current_msgs[0].id
        deleted_count = await memory.delete([oldest_msg_id])
        print(f"  --> 移除了最老消息 (ID: {oldest_msg_id})，移除条数: {deleted_count}")

    print(f">>> 修剪后记忆库容量: {await memory.size()}")
    trimmed_msgs = await memory.get_memory()
    for i, msg in enumerate(trimmed_msgs):
        print(f"  [保留 #{i + 1}] {msg.name}: {msg.content}")


if __name__ == "__main__":
    asyncio.run(demo_in_memory_management())
