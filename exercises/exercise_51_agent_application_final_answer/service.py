"""应用服务层：幂等、超时、LangGraph 执行和 SSE 事件适配。"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from uuid import uuid4

from .graph import AgentGraph
from .memory import SessionMemory
from .models import AgentEvent, AgentRequest, AgentResult, AgentState


class AgentService:
    """把 HTTP 请求转换成图状态，并隔离底层框架异常。"""

    def __init__(self, graph: AgentGraph, memory: SessionMemory | None = None, *, timeout: float = 30.0) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.graph = graph
        self.memory = memory or SessionMemory()
        self.timeout = timeout
        self._results: dict[str, AgentResult] = {}
        self._active: set[asyncio.Task[object]] = set()
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    def _normalize(self, request: AgentRequest) -> AgentRequest:
        request_id = request.request_id or str(uuid4())
        session_id = request.session_id or f"session-{request.user_id}"
        return request.model_copy(update={"request_id": request_id, "session_id": session_id})

    def _initial(self, request: AgentRequest, history: list[dict[str, str]]) -> AgentState:
        return {
            "request": request,
            "session_id": request.session_id or "",
            "history": history,
            "difficulty": request.preferred_difficulty or "normal",
            "plan": [],
            "cursor": 0,
            "task_results": [],
            "revision_count": 0,
            "max_revisions": request.max_revisions,
            "events": [],
            "summary": None,
        }

    async def _run_graph(self, request: AgentRequest) -> AgentResult:
        history = list(await self.memory.load(request.session_id or ""))
        await self.memory.append(request.session_id or "", "user", request.user_input)
        final: AgentState | None = None
        config = {"configurable": {"thread_id": request.request_id}, "recursion_limit": 64}
        async for state in self.graph.build().astream(self._initial(request, history), config, stream_mode="values"):
            final = state
        if final is None:
            raise RuntimeError("graph produced no state")
        summary = final.get("summary")
        if summary:
            await self.memory.append(request.session_id or "", "assistant", summary)
        events = tuple(final.get("events", []))
        return AgentResult(request.request_id or "", request.session_id or "", True, summary, final.get("difficulty", "normal"), events)

    async def run(self, request: AgentRequest) -> AgentResult:
        """执行一次请求；相同 request_id 返回完全相同的缓存结果。"""

        if self._closed:
            raise RuntimeError("agent service is closed")
        normalized = self._normalize(request)
        assert normalized.request_id is not None
        cached = self._results.get(normalized.request_id)
        if cached is not None:
            return cached
        task = asyncio.create_task(self._run_graph(normalized))
        self._active.add(task)
        try:
            result = await asyncio.wait_for(task, self.timeout)
        except asyncio.CancelledError:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            raise
        except Exception as error:  # noqa: BLE001 - 统一错误 envelope
            result = AgentResult(normalized.request_id, normalized.session_id or "", False, None, "unknown", (), type(error).__name__)
        finally:
            self._active.discard(task)
        self._results[normalized.request_id] = result
        return result

    async def stream(self, request: AgentRequest) -> AsyncIterator[AgentEvent]:
        """流式转发 LangGraph values 中新增的事件。"""

        if self._closed:
            raise RuntimeError("agent service is closed")
        normalized = self._normalize(request)
        assert normalized.request_id is not None
        cached = self._results.get(normalized.request_id)
        if cached is not None:
            for event in cached.events:
                yield event
            return
        history = list(await self.memory.load(normalized.session_id or ""))
        await self.memory.append(normalized.session_id or "", "user", normalized.user_input)
        config = {"configurable": {"thread_id": normalized.request_id}, "recursion_limit": 64}
        seen = 0
        emitted: list[AgentEvent] = []
        final: AgentState | None = None
        current = asyncio.current_task()
        if current is not None:
            self._active.add(current)
        try:
            async for state in self.graph.build().astream(self._initial(normalized, history), config, stream_mode="values"):
                final = state
                events = state.get("events", [])
                for event in events[seen:]:
                    seen += 1
                    emitted.append(event)
                    yield event
            if final is not None:
                summary = final.get("summary")
                if summary:
                    await self.memory.append(normalized.session_id or "", "assistant", summary)
                self._results[normalized.request_id] = AgentResult(normalized.request_id, normalized.session_id or "", True, summary, final.get("difficulty", "normal"), tuple(final.get("events", [])))
        except asyncio.CancelledError:
            raise
        except Exception as error:  # noqa: BLE001 - 流式接口也返回统一错误事件
            error_event = AgentEvent(len(emitted) + 1, "error", {"error": type(error).__name__})
            emitted.append(error_event)
            yield error_event
            self._results[normalized.request_id] = AgentResult(
                normalized.request_id,
                normalized.session_id or "",
                False,
                None,
                "unknown",
                tuple(emitted),
                type(error).__name__,
            )
        finally:
            if current is not None:
                self._active.discard(current)

    async def close(self) -> None:
        """取消活动图任务并关闭会话记忆。"""

        if self._closed:
            return
        self._closed = True
        for task in tuple(self._active):
            task.cancel()
        await asyncio.gather(*self._active, return_exceptions=True)
        await self.memory.close()


def encode_sse(event: AgentEvent) -> str:
    """把事件编码为标准 SSE 文本。"""

    return f"event: {event.event}\ndata: {json.dumps({'seq': event.seq, **event.data}, ensure_ascii=False)}\n\n"
