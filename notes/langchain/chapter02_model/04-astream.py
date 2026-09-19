"""LangChain 异步流式输出 (astream) 机制与首字延迟优化实战。

【核心底层机制与知识点深度剖析】：
1. 什么是 astream 异步流式输出？
   - `model.astream(...)` 返回一个异步生成器对象（`AsyncIterator[AIMessageChunk]`）。
   - 它基于 HTTP 分块传输编码（Chunked Transfer Encoding）或 Server-Sent Events (SSE) 协议，
     大模型每生成一个或几个 Token，服务端就立即将数据包推送到客户端网络缓冲区。
2. 为什么流式输出对于现代 Agent/聊天应用至关重要？
   - 首字延迟优化（Time To First Token, TTFT）：
     大模型生成长文本可能耗时 10~30 秒，如果等全部生成完再返回（invoke），用户体验会极差。
     通过流式推送，用户在 300~500ms 内就能看到第一个字，大幅降低主观等待焦虑。
3. 异步并发消费机制：
   - `model.astream(...)` 调用本身只是建立了异步 HTTP 流连接并返回生成器，耗时极低；
   - 随后可通过 `async for chunk in stream_resp:` 逐块消费。若前置有其他本地准备任务，
     可在消费前并发执行，网络层缓冲区会自动暂存已到达的 Token 数据包。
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


async def demo_async_stream() -> None:
    """演示 astream 异步流式输出与本地并发任务调度。"""
    print("=== 演示：astream 的异步（非阻塞）效果 ===")
    start_time = time.perf_counter()
    print("程序开始...")

    # 1. 发起异步流式请求并获取异步迭代器
    # 此时连接已建立，返回的是一个 AsyncIterator[AIMessageChunk]
    print(">>> 发起异步流式调用 (astream)...")
    stream_resp = model.astream("请用一句话解释机器学习的基本概念。")

    # 2. 在等待模型首字或流式传输的同时，主程序继续并发执行本地逻辑
    print(">>> 流式通道已建立，主程序无需阻塞等待，继续执行本地其他任务...")
    for i in range(3):
        # 使用 await asyncio.sleep 允许事件循环在等待期间接收下发的 TCP 分块数据包
        await asyncio.sleep(1)
        elapsed = time.perf_counter() - start_time
        print(f">>> 正在执行第 {i + 1} 个本地任务... (已耗时 {elapsed:.2f}s)")

    # 3. 开始消费流式数据块（打字机逐字渲染）
    print(">>> 本地任务执行完毕，开始流式读取并实时打印响应块...")
    end_time = time.perf_counter()
    print(">>> 流式输出: ", end="", flush=True)

    # 通过 async for 逐块异步迭代 AIMessageChunk
    async for chunk in stream_resp:
        # 兼容性读取：优先获取 .content，降级为字符串转换
        content = getattr(chunk, "content", str(chunk))
        # flush=True 确保终端即时刷新缓冲区，呈现平滑打字机视觉效果
        print(content, end="", flush=True)

    print("\n>>> 流式输出结束\n")
    print(f"=== 总运行耗时: {end_time - start_time:.2f}s ===")


async def main() -> None:
    """异步主入口函数。"""
    await demo_async_stream()


if __name__ == "__main__":
    asyncio.run(main())

