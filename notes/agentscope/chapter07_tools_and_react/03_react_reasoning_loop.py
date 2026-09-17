"""AgentScope 1.0 ReActAgent 推理与工具执行闭环 Demo

知识点：
1. ReActAgent (Reasoning and Acting) 的初始化参数装配
2. Toolkit 挂载与工具自动分发
3. 推理循环：思考 (Thought) -> 工具调用 (Tool Use) -> 工具执行 (Tool Result) -> 最终回答 (Final Answer)
4. 支持配置最大推理步数 (max_iters) 防护死循环
"""

import asyncio
import os
from pathlib import Path

from agentscope.agent import ReActAgent
from agentscope.formatter import OpenAIMultiAgentFormatter
from agentscope.message import Msg, TextBlock
from agentscope.model import OpenAIChatModel
from agentscope.tool import Toolkit, ToolResponse
from dotenv import load_dotenv

env_path = Path(__file__).parents[3] / ".env"
load_dotenv(dotenv_path=env_path, override=True)

API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("CLOSEAI_API_KEY") or "mock-key"
BASE_URL = os.getenv("OPENAI_BASE_URL") or os.getenv("CLOSEAI_BASE_URL")


# 1. 定义 ReAct 智能体所需的业务工具
def get_flight_ticket(departure: str, destination: str) -> ToolResponse:
    """查询两个城市之间的实时航班机票信息。

    Args:
        departure (str): 出发地城市名称，如 'Beijing'。
        destination (str): 目的地城市名称，如 'Shanghai'。
    """
    flights_db = {
        ("Beijing", "Shanghai"): "航班 CA1831: 08:00 起飞，票价 680 元，余票充裕。",
        ("Shenzhen", "Hangzhou"): "航班 CZ3567: 14:30 起飞，票价 520 元，仅剩 3 张。",
    }
    key = (departure, destination)
    result = flights_db.get(key, f"未查询到从 {departure} 到 {destination} 的直飞航班。")
    return ToolResponse(content=[TextBlock(type="text", text=result)])


async def demo_react_agent() -> None:
    print("=== 演示 3：ReActAgent 自主推理与工具协同闭环 ===")

    # 2. 组装工具箱
    toolkit = Toolkit()
    toolkit.register_tool_function(get_flight_ticket)

    # 3. 准备模型与格式化器
    model = OpenAIChatModel(
        model_name="gpt-4o-mini",
        api_key=API_KEY,
        stream=False,
        client_kwargs={"base_url": BASE_URL} if BASE_URL else None,
    )
    formatter = OpenAIMultiAgentFormatter()

    # 4. 实例化开箱即用的 ReActAgent
    assistant = ReActAgent(
        name="TravelAssistant",
        sys_prompt="你是一位专业票务助理，请通过调用航班工具查询并回答用户需求。",
        model=model,
        formatter=formatter,
        toolkit=toolkit,
        max_iters=5,  # 最大思考/调用迭代次数
    )

    print(f">>> ReActAgent 实例化成功: {assistant.name}")
    print(f">>> 当前挂载的工具数量: {len(toolkit.get_json_schemas())}")

    # 5. 用户提问
    user_query = Msg(
        name="Traveler",
        role="user",
        content="请帮我查一下从 Beijing 到 Shanghai 的航班情况。"
    )

    if API_KEY == "mock-key" and not BASE_URL:
        print("\n[教学演示提示] 当前环境未检测到有效 OPENAI_API_KEY，展示架构装配流程完毕。")
        print("[教学演示提示] 配置 API Key 后，ReActAgent 会自主完成：")
        print("  1. Thought: 需要查询 Beijing 到 Shanghai 航班")
        print("  2. Call: get_flight_ticket(departure='Beijing', destination='Shanghai')")
        print("  3. Observe: 获取航班 CA1831 详细信息")
        print("  4. Final Answer: 自然语言汇总并推荐给旅客。")
        return

    try:
        print("\n>>> 开始 ReAct 推理循环 (调用大模型中)...")
        reply = await assistant(user_query)
        print("\n>>> 最终 ReAct 返回回复：")
        print(reply.content)
    except Exception as e:
        print(f"\n[网络或鉴权提示] ReActAgent 调用提示: {e}")


if __name__ == "__main__":
    asyncio.run(demo_react_agent())
