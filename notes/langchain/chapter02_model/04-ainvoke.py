"""LangChain 单次异步调用 (ainvoke) 与 Python 协程调度原理深度实战。

【核心底层机制与知识点深度剖析】：
1. 协程对象 (Coroutine) 与 任务 (Task) 的区别：
   - 当调用 `async def func()` 时，Python 仅仅创建了一个“协程对象”，代码不会开始执行；
   - 只有通过 `asyncio.create_task(coroutine)` 将其包装为 Task 时，该任务才被真正注册进入事件循环的待调度队列中；
   - 此时不需要立即 await 它，只要事件循环拿到 CPU 时间片（比如执行了其他的 `await asyncio.sleep`），后台任务就会自动开始执行。
2. ainvoke 的典型 Agent 业务场景：
   - 异步 Web 框架（FastAPI / Sanic）处理高并发请求；
   - Agent 发起大模型推理的同时，并行查询向量数据库（Vector DB）、检索本地工具或刷新会话缓存；
3. asyncio.gather 的本质：
   - `gather` 本质是“批量等待器 + 结果聚合器”。它并不仅限于启动任务，而是将一组任务同时挂起等待，
     并在全部完成后按原始输入顺序打包成列表返回。
"""

from __future__ import annotations

import asyncio
import os
import time

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

# 从.env文件中加载环境变量
load_dotenv(override=True)

CLOSEAI_API_KEY = os.getenv("CLOSEAI_API_KEY")
CLOSEAI_BASE_URL = os.getenv("CLOSEAI_BASE_URL")

# 初始化统一聊天大模型
model = init_chat_model(
    model="openai:gpt-5.4-mini",
    api_key=CLOSEAI_API_KEY,
    base_url=CLOSEAI_BASE_URL,
)


async def demo_async_invoke() -> None:
    """演示 ainvoke 配合 create_task 实现的单任务非阻塞后台推理。"""
    print("=== 演示：ainvoke 的异步（非阻塞）效果 ===")
    start_time = time.perf_counter()

    print("程序开始...")

    # 1. 创建任务并注册至事件循环 (Task Registration)
    # 这一步发出后，网络 I/O 准备就绪，且不阻塞当前代码流
    print(">>> 发起异步模型调用 (ainvoke)...")
    async_task = asyncio.create_task(model.ainvoke("用一句话解释人工智能。"))

    # 2. 并行执行本地逻辑
    print(">>> 模型请求已在后台发送，主线程继续执行本地其他逻辑...")
    for i in range(3):
        # 通过 await asyncio.sleep 释放执行权，让事件循环驱动底层的 async_task 进行网络收发
        await asyncio.sleep(1)
        elapsed = time.perf_counter() - start_time
        print(f">>> 正在执行第 {i + 1} 个本地任务... (已耗时 {elapsed:.2f}s)")

    # 3. 阻塞等待获取模型最终推理结果
    print(">>> 本地任务完成，检查并获取模型返回结果...")
    response = await async_task

    end_time = time.perf_counter()
    content = getattr(response, "content", str(response))
    print(f">>> 模型返回: {content}")
    print(f"=== 总运行耗时: {end_time - start_time:.2f}s ===")


async def main() -> None:
    """主函数入口。"""
    await demo_async_invoke()


if __name__ == "__main__":
    asyncio.run(main())
