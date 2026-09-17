"""AgentScope 1.0 架构全景与核心模块自省工具

知识点：
1. 掌握 AgentScope 1.0 各大核心子包的职责划分
2. 了解现代模块命名与关键导出类（如 agent, pipeline, model, tool, memory 等）
3. 验证本地开发环境组件完整性
"""

import agentscope
import agentscope.agent as agent_mod
import agentscope.formatter as fmt_mod
import agentscope.mcp as mcp_mod
import agentscope.memory as mem_mod
import agentscope.message as msg_mod
import agentscope.model as model_mod
import agentscope.pipeline as pipe_mod
import agentscope.session as sess_mod
import agentscope.tool as tool_mod
import agentscope.tracing as tr_mod


def inspect_agentscope_system() -> None:
    print("=================================================================")
    print(f"       🔭 AgentScope 核心模块全景自省 (v{agentscope.__version__})")
    print("=================================================================")

    modules_to_inspect = [
        ("agentscope.agent", agent_mod, "智能体核心基类与角色 (AgentBase, ReActAgent, UserAgent)"),
        ("agentscope.message", msg_mod, "通信消息载体与 Block 体系 (Msg, TextBlock, ImageBlock, ToolUseBlock)"),
        ("agentscope.pipeline", pipe_mod, "工作流与广播编排 (MsgHub, SequentialPipeline, FanoutPipeline)"),
        ("agentscope.model", model_mod, "统一大模型封装层 (OpenAIChatModel, DashScopeChatModel 等)"),
        ("agentscope.tool", tool_mod, "工具服务套件 (Toolkit, ToolResponse, 内置沙箱执行工具)"),
        ("agentscope.memory", mem_mod, "记忆组件 (InMemoryMemory, Mem0LongTermMemory, AsyncSQLAlchemyMemory)"),
        ("agentscope.formatter", fmt_mod, "模型 Prompt 角色转译器 (MultiAgentFormatter, ChatFormatter)"),
        ("agentscope.session", sess_mod, "持久化会话管理器 (JSONSession, RedisSession)"),
        ("agentscope.mcp", mcp_mod, "Model Context Protocol 标准工具生态接入"),
        ("agentscope.tracing", tr_mod, "OpenTelemetry 与 Studio 分布式追踪系统"),
    ]

    for mod_name, module_obj, desc in modules_to_inspect:
        exports = [name for name in dir(module_obj) if not name.startswith("_")]
        print(f"\n📦 【{mod_name}】")
        print(f"   说明: {desc}")
        print(f"   核心导出数量: {len(exports)} 个")
        print(f"   代表性类/函数: {', '.join(exports[:6])}{' ...' if len(exports) > 6 else ''}")

    print("\n=================================================================")
    print(">>> 结论：当前项目虚拟环境已完整具备 AgentScope 1.0 全部功能套件！")
    print("=================================================================")


if __name__ == "__main__":
    inspect_agentscope_system()
