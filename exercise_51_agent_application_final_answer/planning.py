"""LangChain 规划器：用提示模板和 Runnable 生成可预测计划。"""

from __future__ import annotations

import hashlib
from collections.abc import Awaitable, Callable

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda

from .models import AgentRequest, PlanTask


class Planner:
    """真实项目中可替换为结构化 LLM 输出；默认链只负责提示与确定性解析。"""

    def __init__(self, plan_generator: Callable[[str], list[str]] | None = None) -> None:
        self.prompt = ChatPromptTemplate.from_messages(
            [("system", "你是广告诊断 Planner，只输出按行排列的任务名。"), ("human", "用户输入：{user_input}\n上下文：{context}")]
        )
        self._generator = plan_generator or self._default_generator
        self._chain = self.prompt | RunnableLambda(self._render)

    def _render(self, prompt_value: object) -> list[str]:
        """将 ChatPromptValue 转成纯文本交给可替换的确定性生成器。"""

        text = prompt_value.to_string() if hasattr(prompt_value, "to_string") else str(prompt_value)
        return self._generator(text)

    @staticmethod
    def _default_generator(text: str) -> list[str]:
        lowered = text.casefold()
        tasks = ["inspect_request", "recommend_action"]
        if "指标" in text or "账户" in text or "metric" in lowered or "account" in lowered:
            tasks.insert(1, "query_account")
        return tasks

    async def plan(self, request: AgentRequest, context: str) -> list[PlanTask]:
        """通过 Runnable 生成任务，稳定哈希作为任务 id。"""

        raw_tasks = await _maybe_await(self._chain.ainvoke({"user_input": request.user_input, "context": context}))
        if not isinstance(raw_tasks, list) or len(raw_tasks) < 2:
            raise ValueError("planner must produce at least two tasks")
        unique = list(dict.fromkeys(str(item).strip() for item in raw_tasks if str(item).strip()))
        if len(unique) != len(raw_tasks):
            raise ValueError("planner task names must be unique and non-blank")
        return [PlanTask(hashlib.sha1(f"{request.request_id}:{name}".encode()).hexdigest()[:10], name) for name in unique]


async def _maybe_await(value: object) -> object:
    if isinstance(value, Awaitable):
        return await value
    return value
