"""AgentScope 1.0 通义千问 DashScope 大模型接入 Demo

知识点：
1. DashScopeChatModel 初始化与阿里百炼 API 对接
2. 支持模型系列（qwen-max, qwen-plus, qwen-turbo 等）
3. enable_thinking 开启深度推理思考链
"""

import asyncio
import os
from pathlib import Path

from agentscope.model import DashScopeChatModel
from dotenv import load_dotenv

env_path = Path(__file__).parents[3] / ".env"
load_dotenv(dotenv_path=env_path, override=True)

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY") or "mock-dashscope-key"


async def demo_dashscope_model() -> None:
    print("=== 演示：DashScopeChatModel 通义千问模型配置 ===")

    # 1. 实例化通义千问模型包装器
    # DashScopeChatModel 专门为阿里云模型进行了深度适配
    model = DashScopeChatModel(
        model_name="qwen-max",
        api_key=DASHSCOPE_API_KEY,
        stream=False,                 # 非流式直接获取完整结果
        enable_thinking=False,        # 开启后支持长思考模型 (如 qwen-plus 的思考链)
        generate_kwargs={
            "temperature": 0.5,
            "top_p": 0.8,
        }
    )

    print(f">>> DashScope 模型封装成功: {model.model_name}")
    print(f">>> 鉴权 Key 掩码: {DASHSCOPE_API_KEY[:6]}******")

    messages = [
        {"role": "system", "content": "你是一位精通通义千问大模型与 Agent 架构的顾问。"},
        {"role": "user", "content": "请用三点列出 DashScope 在 AgentScope 中的优势。"},
    ]

    if DASHSCOPE_API_KEY == "mock-dashscope-key":
        print("\n[提示] 当前未配置 DASHSCOPE_API_KEY，跳过远程 API 调用。")
        print("[提示] 真实配置后，运行本脚本可直接获取通义千问的结构化回复。")
        return

    try:
        print("\n>>> 发起调用...")
        response = await model(messages)
        print(f">>> 收到响应 ID: {response.id}")
        if response.content:
            print(f">>> 返回文本: {response.content[0].text}")
    except Exception as e:
        print(f"\n[提示] 调用异常 (网络连通或 Key 未激活): {e}")


if __name__ == "__main__":
    asyncio.run(demo_dashscope_model())
