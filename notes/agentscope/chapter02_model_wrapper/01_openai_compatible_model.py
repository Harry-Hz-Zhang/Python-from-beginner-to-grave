"""AgentScope 1.0 OpenAI 兼容大模型接入与流式调用 Demo

知识点：
1. OpenAIChatModel 的初始化与 client_kwargs 自定义 base_url
2. 构造 messages 格式化消息调用模型
3. 流式（Streaming）与非流式调用模式
4. 从 .env 读取配置并在无 Key 时优雅降级提示
"""

import asyncio
import os
from pathlib import Path

from agentscope.model import OpenAIChatModel
from dotenv import load_dotenv

# 加载项目根目录的 .env 环境变量
env_path = Path(__file__).parents[3] / ".env"
load_dotenv(dotenv_path=env_path, override=True)

API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("CLOSEAI_API_KEY") or "mock-key"
BASE_URL = os.getenv("OPENAI_BASE_URL") or os.getenv("CLOSEAI_BASE_URL")


async def demo_openai_model() -> None:
    print("=== 演示：使用 OpenAIChatModel 进行调用与流式生成 ===")

    # 1. 实例化 OpenAIChatModel
    # 无论是 OpenAI 官方，还是 DeepSeek、通义兼容接口、Ollama，均可在此配置
    model = OpenAIChatModel(
        model_name="gpt-4o-mini",
        api_key=API_KEY,
        stream=True,  # 开启流式生成
        client_kwargs={"base_url": BASE_URL} if BASE_URL else None,
        generate_kwargs={"temperature": 0.7, "max_tokens": 150},
    )

    print(f">>> 模型初始化完成: {model.model_name}")
    print(f">>> 当前 API Endpoint: {BASE_URL or '默认官方端点'}")

    # 2. 准备请求输入 (符合大模型标准的 roles)
    messages = [
        {"role": "system", "content": "你是一位简明扼要的 Python Agent 架构专家。"},
        {"role": "user", "content": "用一句话概括 AgentScope 的核心设计优势。"},
    ]

    # 3. 模拟或真实调用
    if API_KEY == "mock-key" and not BASE_URL:
        print("\n[提示] 检测到当前未配置真实的 OPENAI_API_KEY，跳过网络调用以保护环境。")
        print("[提示] 在配置好 .env 后，直接运行本脚本即可体验流式打字效果。")
        return

    try:
        print("\n>>> 开始调用模型 (流式生成中)...")
        # 非流式直接 await model(messages)
        # 流式返回 AsyncGenerator
        response_gen = await model(messages)

        full_content = ""
        async for chunk in response_gen:
            # chunk 是 ChatResponse 对象
            if chunk.content:
                for block in chunk.content:
                    if hasattr(block, "text") and block.text:
                        print(block.text, end="", flush=True)
                        full_content += block.text
        print("\n\n>>> 模型调用结束，完整输出捕获成功！")

    except Exception as e:
        print(f"\n[网络或鉴权提示] 调用出现异常 (通常为网络连通性或 Key 失效): {e}")


if __name__ == "__main__":
    asyncio.run(demo_openai_model())
