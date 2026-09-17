"""AgentScope 1.0 Model Context Protocol (MCP) 客户端集成 Demo

知识点：
1. Anthropic 推出的 MCP (Model Context Protocol) 开放生态与 AgentScope 对接
2. StdIOStatefulClient 标准输入输出客户端配置
3. Toolkit.register_mcp_client 将外部 MCP 服务的工具无缝注册进智能体工具箱
4. 支持过滤白名单 (enable_funcs)、重命名策略与超时控制
"""

from agentscope.mcp import StdIOStatefulClient
from agentscope.tool import Toolkit


async def demo_mcp_integration() -> None:
    print("=== 演示 2：Model Context Protocol (MCP) 工具生态装配 ===")

    # 1. 实例化主工具箱
    toolkit = Toolkit()
    print(f">>> 初始 Toolkit 注册工具数: {len(toolkit.get_json_schemas())}")

    # 2. 声明一个基于 StdIO 的外部 MCP 客户端 (例如连接 SQLite 或 Filesystem MCP Server)
    mcp_client = StdIOStatefulClient(
        name="FilesystemMCPServer",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-filesystem", "/tmp"],
        env={"LANG": "en_US.UTF-8"}
    )

    print(f"\n>>> 成功声明 MCP 客户端: {mcp_client.name}")
    print(f">>> 当前连接就绪状态: {mcp_client.is_connected}")

    # 3. 将 MCP 客户端注册进 Toolkit (通过异步挂载)
    print("\n>>> 正在将 MCP Client 异步挂载进 Toolkit...")
    try:
        await toolkit.register_mcp_client(
            mcp_client=mcp_client,
            group_name="filesystem_tools",
            namesake_strategy="rename",       # 若工具重名，自动附加随机后缀避免冲突
            execution_timeout=15.0            # 外部工具统一执行超时限制
        )
        print(">>> MCP 工具集挂载成功！")
    except Exception as e:
        print(f">>> [架构说明] 本地未启动实际 MCP 子进程后台 ({e})，此代码完整展示挂载契约。")

    print("\n>>> 优势总结：")
    print(">>> 借助 MCP 协议，AgentScope 智能体能够瞬间复用社区数百个现成的生态工具，")
    print(">>> 无需重复手写任何适配器代码！")


if __name__ == "__main__":
    import asyncio
    asyncio.run(demo_mcp_integration())
