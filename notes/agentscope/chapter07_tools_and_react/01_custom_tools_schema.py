"""AgentScope 1.0 自定义工具函数注册与 JSON Schema 自动解析 Demo

知识点：
1. 工具函数的标准编写规范：参数类型注解 (Type Hints) + Google Docstring
2. Toolkit.register_tool_function 自动提取大模型 Function Calling Schema
3. 通过 ToolUseBlock 触发 await tk.call_tool_function 执行
4. ToolResponse 标准返回结构
"""

import asyncio
import json

from agentscope.message import TextBlock, ToolUseBlock
from agentscope.tool import Toolkit, ToolResponse


# 1. 按照规范编写业务工具函数
def query_stock_price(ticker: str, currency: str = "USD") -> ToolResponse:
    """查询指定股票代码的实时市场价格。

    Args:
        ticker (str): 股票交易代码，例如 'AAPL', 'MSFT', 'BABA'。
        currency (str, optional): 货币单位，默认为 'USD'。
    """
    # 模拟真实行情数据库查询
    mock_market = {
        "AAPL": 224.50,
        "MSFT": 435.20,
        "BABA": 88.60,
    }

    price = mock_market.get(ticker.upper())
    if price is not None:
        result_text = f"股票 {ticker.upper()} 当前实时价格为: {price} {currency}"
    else:
        result_text = f"未收录股票代码 {ticker.upper()} 的行情数据。"

    return ToolResponse(
        content=[TextBlock(type="text", text=result_text)],
        metadata={"ticker": ticker, "status": "OK" if price else "NOT_FOUND"}
    )


async def demo_custom_tools() -> None:
    print("=== 演示 1：Toolkit 工具注册与 Schema 自动推导 ===")

    # 2. 实例化 Toolkit 并注册函数
    toolkit = Toolkit()
    toolkit.register_tool_function(query_stock_price)

    # 3. 提取生成的标准 JSON Schema (传递给大模型 Tools 参数)
    schemas = toolkit.get_json_schemas()
    print(">>> 自动化生成的模型 Function Calling JSON Schema：")
    print(json.dumps(schemas, ensure_ascii=False, indent=2))

    # 4. 模拟大模型发出的工具调用请求 (ToolUseBlock)
    mock_model_tool_call = ToolUseBlock(
        id="call_stock_9981",
        name="query_stock_price",
        input={"ticker": "AAPL", "currency": "USD"}
    )

    print(f"\n>>> 模拟触发工具调用: {mock_model_tool_call}")

    # 5. 通过 Toolkit 执行工具调用并消费异步流
    response_gen = await toolkit.call_tool_function(mock_model_tool_call)

    print(">>> 工具执行返回结果流：")
    async for chunk in response_gen:
        # chunk 为 ToolResponse 对象
        for block in chunk.content:
            print(f"  [Tool Output] {block['text']}")


if __name__ == "__main__":
    asyncio.run(demo_custom_tools())
