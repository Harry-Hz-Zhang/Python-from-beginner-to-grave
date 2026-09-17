"""AgentScope 大模型调用极简示例

本文件是 AgentScope 模型调用的快捷入口。
更完整、细致的教程请参阅：
👉 notes/agentscope/chapter02_model_wrapper/
   - 01_openai_compatible_model.py (OpenAI / DeepSeek / Ollama 接入)
   - 02_dashscope_model.py (通义千问 DashScope 接入与思考模式)
   - 03_formatter_mapping.py (多智能体 Prompt 格式化转译)
"""

import asyncio
import os
from pathlib import Path

from agentscope.model import OpenAIChatModel
from dotenv import load_dotenv

# 加载环境变量
load_dotenv(dotenv_path=Path(__file__).parents[2] / ".env", override=True)

API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("CLOSEAI_API_KEY") or "mock-key"
BASE_URL = os.getenv("OPENAI_BASE_URL") or os.getenv("CLOSEAI_BASE_URL")


async def main() -> None:
    print("=== AgentScope 大模型极简调用 Demo ===")
    model = OpenAIChatModel(
        model_name="gpt-4o-mini",
        api_key=API_KEY,
        stream=False,
        client_kwargs={"base_url": BASE_URL} if BASE_URL else None,
    )

    messages = [
        {"role": "system", "content": "你是一位精通 Python 的 AI 专家。"},
        {"role": "user", "content": "用一句话介绍 AgentScope 框架。"},
    ]

    if API_KEY == "mock-key" and not BASE_URL:
        print("[提示] 未配置有效的 API Key，请在 .env 中设置后运行。")
        return

    try:
        response = await model(messages)
        if response.content:
            print("模型输出:", response.content[0].text)
    except Exception as e:
        print(f"调用出现提示或异常: {e}")


if __name__ == "__main__":
    asyncio.run(main())
