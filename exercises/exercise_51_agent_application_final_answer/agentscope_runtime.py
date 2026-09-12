"""AgentScope 适配层：消息包装、Agent 工厂和确定性 fake runner。"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Protocol

from agentscope.message import Msg
from agentscope.tool import Toolkit


class AgentLike(Protocol):
    async def __call__(self, message: Msg) -> Msg: ...


AgentFactory = Callable[[str, Toolkit], AgentLike]


class AgentScopeRunner:
    """屏蔽 AgentScope Msg 与应用字符串之间的转换。"""

    def __init__(self, agent_factory: AgentFactory) -> None:
        self.agent_factory = agent_factory

    async def reply(self, session_id: str, text: str, toolkit: Toolkit) -> str:
        """构造用户 Msg，调用 AgentScope agent 并提取文本。"""

        if not text.strip():
            raise ValueError("agent input cannot be blank")
        agent = self.agent_factory(session_id, toolkit)
        response = agent(Msg(name="user", content=text, role="user"))
        if inspect.isawaitable(response):
            response = await response
        if response is None:
            raise RuntimeError("agent returned no message")
        content = response.get_text_content()
        if not content:
            raise RuntimeError("agent returned empty text")
        return content


class DeterministicAgent:
    """不访问网络的 fake AgentScope agent，供题目测试和 demo 使用。"""

    def __init__(self, session_id: str, toolkit: Toolkit, prefix: str = "fake") -> None:
        self.session_id, self.toolkit, self.prefix = session_id, toolkit, prefix
        self.calls: list[Msg] = []

    async def __call__(self, message: Msg) -> Msg:
        self.calls.append(message)
        return Msg(name="assistant", role="assistant", content=f"{self.prefix}:{message.get_text_content()}")


def fake_factory(prefix: str = "fake") -> AgentFactory:
    """生成可断言的 DeterministicAgent 工厂。"""

    return lambda session_id, toolkit: DeterministicAgent(session_id, toolkit, prefix)
