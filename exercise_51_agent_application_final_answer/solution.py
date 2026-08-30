"""第 51 题标准答案入口与无密钥 demo。"""

from __future__ import annotations

import asyncio

from .agentscope_runtime import AgentScopeRunner, DeterministicAgent, fake_factory
from .app import create_app
from .graph import AgentGraph
from .memory import SessionMemory
from .models import AgentEvent, AgentRequest, AgentResult, AgentState, PlanTask, TaskResult
from .planning import Planner
from .service import AgentService, encode_sse
from .tools import build_toolkit, decode_tool_response

__all__ = [
    "AgentEvent",
    "AgentGraph",
    "AgentRequest",
    "AgentResult",
    "AgentScopeRunner",
    "AgentService",
    "AgentState",
    "DeterministicAgent",
    "PlanTask",
    "Planner",
    "SessionMemory",
    "TaskResult",
    "build_toolkit",
    "create_app",
    "decode_tool_response",
    "encode_sse",
    "fake_factory",
]


def build_demo_service() -> AgentService:
    """装配一个与真实模型完全解耦的本地服务。"""

    graph = AgentGraph(
        Planner(),
        AgentScopeRunner(fake_factory("demo")),
        {"10001": {"spend": 100, "conversions": 3}},
    )
    return AgentService(graph, timeout=2)


async def demo() -> None:
    """验证 normal 主链路、事件和幂等缓存。"""

    service = build_demo_service()
    request = AgentRequest(
        request_id="demo-1",
        session_id="s1",
        user_id="u1",
        advertiser_id="10001",
        user_input="请分析账户指标并给出建议",
    )
    result = await service.run(request)
    assert result.success and result.summary and result.events[-1].event == "summary"
    assert await service.run(request) == result
    await service.close()


if __name__ == "__main__":
    asyncio.run(demo())
