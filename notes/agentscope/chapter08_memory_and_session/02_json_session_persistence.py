"""AgentScope 1.0 JSONSession 跨会话持久化与状态恢复 Demo

知识点：
1. JSONSession 的目录配置与会话状态落盘
2. 以 (user_id, session_id) 隔离多租户上下文
3. 模拟应用重启后恢复 Agent / Memory 状态
4. 生产环境多会话生命周期管理
"""

import asyncio
import shutil
from pathlib import Path

from agentscope.memory import InMemoryMemory
from agentscope.message import Msg
from agentscope.session import JSONSession


async def demo_json_session() -> None:
    print("=== 演示 2：JSONSession 多租户持久化与断点热重载 ===")

    # 1. 准备本地会话持久化目录
    storage_dir = Path(__file__).parent / "session_storage"
    if storage_dir.exists():
        shutil.rmtree(storage_dir)
    storage_dir.mkdir(parents=True, exist_ok=True)

    session_mgr = JSONSession(save_dir=str(storage_dir))

    user_id = "user_corp_998"
    session_id = "sess_arch_review_01"

    # 2. 会话第一阶段：用户发起讨论并存入工作记忆
    print(f"\n>>> 阶段一：用户 [{user_id}] 发起首轮会话...")
    memory_stage1 = InMemoryMemory()
    await memory_stage1.add(Msg(name="User", role="user", content="我们决定在第三季度迁移至微服务架构。"))
    await memory_stage1.add(Msg(name="Assistant", role="assistant", content="收到，请优先评估各服务间的数据强一致性要求。"))

    # 持久化保存会话状态
    await session_mgr.save_session_state(
        session_id=session_id,
        user_id=user_id,
        working_memory=memory_stage1
    )
    print(f">>> 会话状态已原子化存盘至: {storage_dir.name}")

    # 3. 模拟应用重启或新请求进入另一个工作线程
    print("\n>>> 阶段二：模拟服务器重启，重建全新的内存对象并从磁盘加载...")
    new_memory = InMemoryMemory()

    # 从 JSON 恢复特定租户的历史状态
    await session_mgr.load_session_state(
        session_id=session_id,
        user_id=user_id,
        allow_not_exist=False,
        working_memory=new_memory
    )

    print(f">>> 加载成功！恢复的历史消息条数: {await new_memory.size()}")
    restored_msgs = await new_memory.get_memory()
    for m in restored_msgs:
        print(f"  [历史还原] {m.name}: {m.content}")

    # 4. 继续追加新一轮对话并再次保存
    print("\n>>> 阶段三：基于恢复的历史上下文追加新消息并再次同步...")
    await new_memory.add(Msg(name="User", role="user", content="数据库层面我们打算采用分布式事务 Seata。"))
    await session_mgr.save_session_state(
        session_id=session_id,
        user_id=user_id,
        working_memory=new_memory
    )

    print(f">>> 最新总消息数: {await new_memory.size()}")

    # 清理演示目录
    if storage_dir.exists():
        shutil.rmtree(storage_dir)
        print("\n>>> 临时会话存储目录已清理。")


if __name__ == "__main__":
    asyncio.run(demo_json_session())
