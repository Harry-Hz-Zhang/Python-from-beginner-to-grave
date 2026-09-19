"""LangChain 异步批量接口 (abatch) 机制与事件循环非阻塞实战。

【核心知识点剖析】：
1. 什么是 abatch？
   - LangChain 的 Runnable 统一协议提供了 `invoke`（单次同步）、`batch`（批量同步）、
     `ainvoke`（单次异步）和 `abatch`（批量异步）。
   - `abatch` 接收一个输入列表，并发地向上游大语言模型供应商发起多个并发推理请求。
2. 为什么需要 create_task + abatch？
   - 如果直接 `responses = await model.abatch(questions)`，当前主协程会在此处暂停（挂起），
     直到所有批量结果返回才能继续往下走；
   - 通过 `batch_task = asyncio.create_task(model.abatch(questions))`，我们把批量请求包装为
     一个后台并发任务立即注册进 Python 事件循环（Event Loop）。
   - 此时主协程可以继续执行本地密集运算或渲染（如通过 `await asyncio.sleep(1)` 主动出让 CPU 控制权），
     后台任务利用 I/O 空闲窗口执行网络数据收发，实现真正的端到端非阻塞重叠。
"""

import asyncio
import os
import time

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

# 从项目根目录或当前环境的 .env 文件中加载敏感配置
load_dotenv(override=True)

CLOSEAI_API_KEY = os.getenv("CLOSEAI_API_KEY")
CLOSEAI_BASE_URL = os.getenv("CLOSEAI_BASE_URL")

# 初始化统一聊天模型实例（模型名称、认证密钥与代理网关地址）
model = init_chat_model(
    model="openai:gpt-5.4-mini",
    api_key=CLOSEAI_API_KEY,
    base_url=CLOSEAI_BASE_URL,
)


async def demo_async_batch() -> None:
    """演示异步批量调用的非阻塞与事件循环协作特性。"""
    print("=== 演示：abatch 的异步（非阻塞）效果 ===")
    start_time = time.perf_counter()  # 高精度计时器记录起始时间戳

    print("程序开始...")

    # 1. 准备待并发推理的问题列表
    questions = [
        "用一句话说明深度学习与传统机器学习的区别",
        "中国首都在哪里？",
    ]

    # 2. 发起异步批量请求并立即交由事件循环后台调度
    # 关键机制：asyncio.create_task 会立即返回一个 Task 对象，不会阻塞后续代码执行
    print(">>> 发起异步批量调用 (abatch)...")
    batch_task = asyncio.create_task(model.abatch(questions))

    # 3. 在模型进行云端网络 I/O 与推理排队的同时，主程序并发执行本地任务
    print(">>> 批量任务已在后台运行，主程序继续执行本地业务逻辑...")
    for i in range(3):
        # 核心关键：await asyncio.sleep(1) 挂起当前协程 1 秒并让出控制权，
        # 驱动事件循环去执行并接收 batch_task 的底层网络包
        await asyncio.sleep(1)
        elapsed = time.perf_counter() - start_time
        print(f">>> 正在执行第 {i + 1} 个本地任务... (已耗时 {elapsed:.2f}s)")

    # 4. 本地逻辑处理完毕后，await 汇聚等待模型批量返回结果
    print(">>> 本地任务已完成，现在获取后台批量任务的结果...")
    # 若此时后台 batch_task 已经提前返回，await 会瞬间拿到结果；若尚未返回，则在此等待其完成
    responses = await batch_task

    end_time = time.perf_counter()

    # 5. 遍历并格式化输出各批次大模型回复
    for idx, response in enumerate(responses, start=1):
        content = getattr(response, "content", str(response))
        print(f">>> 响应 [{idx}]: {content}")

    print(f"=== 总运行耗时: {end_time - start_time:.2f}s ===")


async def main() -> None:
    """异步主入口函数。"""
    await demo_async_batch()


if __name__ == "__main__":
    asyncio.run(main())

