"""LangGraph 编排层：上下文、理解、计划、执行、复盘和总结。"""

from __future__ import annotations

from dataclasses import replace
from threading import Lock

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from .agentscope_runtime import AgentScopeRunner
from .models import AgentEvent, AgentState, TaskResult
from .planning import Planner
from .tools import build_toolkit


class AgentGraph:
    """可注入依赖的状态图；编译过程只执行一次。"""

    def __init__(
        self,
        planner: Planner,
        runner: AgentScopeRunner,
        account_data: dict[str, dict[str, object]],
        *,
        checkpointer: MemorySaver | None = None,
        fail_tasks: set[str] | None = None,
    ) -> None:
        self.planner, self.runner = planner, runner
        self.account_data = account_data
        self.checkpointer = checkpointer or MemorySaver()
        self.fail_tasks = fail_tasks or set()
        self._compiled = None
        self._lock = Lock()

    def build(self):
        """惰性、线程安全地缓存 CompiledStateGraph。"""

        with self._lock:
            if self._compiled is None:
                self._compiled = self._compile()
            return self._compiled

    def _compile(self):
        graph = StateGraph(AgentState)
        graph.add_node("context", self._context)
        graph.add_node("understanding", self._understanding)
        graph.add_node("easy", self._easy)
        graph.add_node("planner", self._planner)
        graph.add_node("executor", self._executor)
        graph.add_node("revisor", self._revisor)
        graph.add_node("summary", self._summary)
        graph.add_edge(START, "context")
        graph.add_edge("context", "understanding")
        graph.add_conditional_edges("understanding", self._difficulty_route, {"easy": "easy", "normal": "planner"})
        graph.add_edge("easy", "summary")
        graph.add_edge("planner", "executor")
        graph.add_edge("executor", "revisor")
        graph.add_conditional_edges("revisor", self._revision_route, {"retry": "executor", "continue": "executor", "summary": "summary"})
        graph.add_edge("summary", END)
        return graph.compile(checkpointer=self.checkpointer)

    async def _context(self, state: AgentState) -> dict[str, object]:
        history = state.get("history", [])
        context = "\n".join(f"{item['role']}: {item['content']}" for item in history[-6:])
        return {"context": context, "events": [self._event(state, "context", {"history": len(history)})]}

    async def _understanding(self, state: AgentState) -> dict[str, object]:
        request = state["request"]
        difficulty = request.preferred_difficulty or ("easy" if len(request.user_input) < 12 else "normal")
        return {"difficulty": difficulty, "events": [self._event(state, "context", {"difficulty": difficulty})]}

    async def _easy(self, state: AgentState) -> dict[str, object]:
        request = state["request"]
        text = await self.runner.reply(state["session_id"], request.user_input, build_toolkit(self.account_data))
        result = TaskResult("direct", True, text)
        return {"task_results": [result], "events": [self._event(state, "token", {"text": text})], "cursor": 1}

    async def _planner(self, state: AgentState) -> dict[str, object]:
        tasks = await self.planner.plan(state["request"], state.get("context", ""))
        return {"plan": tasks, "cursor": 0, "events": [self._event(state, "plan", {"tasks": [task.instruction for task in tasks]})]}

    async def _executor(self, state: AgentState) -> dict[str, object]:
        plan = state.get("plan", [])
        cursor = state.get("cursor", 0)
        if cursor >= len(plan):
            return {"next_action": "summary"}
        task = plan[cursor]
        if task.instruction in self.fail_tasks:
            result = TaskResult(task.task_id, False, None, "deterministic task failure")
        else:
            try:
                output = await self.runner.reply(state["session_id"], task.instruction, build_toolkit(self.account_data))
                result = TaskResult(task.task_id, True, output)
            except Exception as error:  # noqa: BLE001 - 统一为任务结果
                result = TaskResult(task.task_id, False, None, type(error).__name__)
        event_name = "tool" if task.instruction in {"query_account", "recommend_action"} else "token"
        return {"task_results": [result], "cursor": cursor + 1, "events": [self._event(state, event_name, {"task_id": task.task_id, "success": result.success})]}

    async def _revisor(self, state: AgentState) -> dict[str, object]:
        results = state.get("task_results", [])
        current = results[-1] if results else None
        revisions = state.get("revision_count", 0)
        max_revisions = state.get("max_revisions", 1)
        if current and not current.success:
            if revisions < max_revisions:
                retry = replace(
                    state["plan"][state.get("cursor", 1) - 1],
                    task_id=f"{current.task_id}-retry",
                    instruction="recommend_action",
                )
                return {
                    "plan": [*state.get("plan", []), retry],
                    "revision_count": revisions + 1,
                    "next_action": "retry",
                    "events": [self._event(state, "revision", {"retry": retry.task_id})],
                }
            action = "summary"
        else:
            action = "summary" if state.get("cursor", 0) >= len(state.get("plan", [])) else "continue"
        return {"next_action": action, "events": [self._event(state, "revision", {"action": action, "revision_count": revisions})]}

    async def _summary(self, state: AgentState) -> dict[str, object]:
        results = state.get("task_results", [])
        successful = [item.output for item in results if item.success and item.output]
        failed = [item.error for item in results if not item.success]
        summary = "；".join(successful) if successful else "未生成可用结果"
        if failed:
            summary += f"（失败 {len(failed)} 项）"
        return {"summary": summary, "events": [self._event(state, "summary", {"success": not failed})]}

    @staticmethod
    def _difficulty_route(state: AgentState) -> str:
        return state.get("difficulty", "normal")

    @staticmethod
    def _revision_route(state: AgentState) -> str:
        return state.get("next_action", "summary")

    @staticmethod
    def _event(state: AgentState, event: str, data: dict[str, object]) -> AgentEvent:
        return AgentEvent(len(state.get("events", [])) + 1, event, data)
