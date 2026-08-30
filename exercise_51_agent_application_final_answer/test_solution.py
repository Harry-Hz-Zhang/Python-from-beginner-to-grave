"""第 51 题参考答案的契约测试：只使用确定性 fake，不访问网络。"""

from __future__ import annotations

import asyncio
from dataclasses import FrozenInstanceError

import httpx
import pytest
from agentscope.message import Msg
from fastapi import FastAPI
from pydantic import ValidationError

from .agentscope_runtime import AgentScopeRunner, DeterministicAgent, fake_factory
from .app import create_app
from .graph import AgentGraph
from .memory import SessionMemory
from .models import AgentEvent, AgentRequest, PlanTask, TaskResult
from .planning import Planner
from .service import AgentService, encode_sse
from .tools import build_toolkit, decode_tool_response


def make_graph(*, fail_tasks: set[str] | None = None) -> AgentGraph:
    return AgentGraph(
        Planner(),
        AgentScopeRunner(fake_factory("fake")),
        {"ad-1": {"spend": 100, "conversions": 3}},
        fail_tasks=fail_tasks,
    )


def make_request(**updates: object) -> AgentRequest:
    values: dict[str, object] = {
        "request_id": "req-1",
        "session_id": "session-1",
        "user_id": "user-1",
        "advertiser_id": "ad-1",
        "user_input": "请分析账户指标并给出建议",
    }
    values.update(updates)
    return AgentRequest(**values)


def test_request_strips_text_and_forbids_extra_fields() -> None:
    request = AgentRequest(user_id=" u ", advertiser_id=" ad ", user_input=" hello ")
    assert request.user_id == "u"
    assert request.advertiser_id == "ad"
    assert request.user_input == "hello"
    with pytest.raises(ValidationError):
        AgentRequest(user_id="u", advertiser_id="ad", user_input="x", unexpected=True)


def test_request_rejects_blank_difficulty_and_revision_bounds() -> None:
    with pytest.raises(ValidationError):
        AgentRequest(user_id=" ", advertiser_id="ad", user_input="x")
    with pytest.raises(ValidationError):
        AgentRequest(user_id="u", advertiser_id="ad", user_input="x", preferred_difficulty="hard")
    for value in (-1, 3):
        with pytest.raises(ValidationError):
            AgentRequest(user_id="u", advertiser_id="ad", user_input="x", max_revisions=value)


def test_domain_dataclasses_are_frozen() -> None:
    task = PlanTask("id", "inspect")
    result = TaskResult("id", True, "ok")
    event = AgentEvent(1, "token", {"text": "ok"})
    with pytest.raises(FrozenInstanceError):
        task.instruction = "changed"  # type: ignore[misc]
    assert result.success and event.seq == 1


def test_toolkit_schema_response_and_input_isolation() -> None:
    account_data = {"ad-1": {"spend": 100}}
    toolkit = build_toolkit(account_data)
    names = {schema["function"]["name"] for schema in toolkit.get_json_schemas()}
    assert names == {"query_account", "recommend_action"}
    response = toolkit.tools["query_account"].original_func("ad-1")
    assert '"spend": 100' in decode_tool_response(response)
    response.content[0]["text"] = "mutated"
    assert account_data == {"ad-1": {"spend": 100}}
    safe = toolkit.tools["query_account"].original_func(" ")
    assert '"ok": false' in decode_tool_response(safe)


@pytest.mark.asyncio
async def test_agentscope_runner_wraps_msg_and_extracts_text() -> None:
    created: list[DeterministicAgent] = []

    def factory(session_id: str, toolkit) -> DeterministicAgent:  # type: ignore[no-untyped-def]
        agent = DeterministicAgent(session_id, toolkit, "reply")
        created.append(agent)
        return agent

    text = await AgentScopeRunner(factory).reply("s1", "hello", build_toolkit({}))
    assert text == "reply:hello"
    message = created[0].calls[0]
    assert isinstance(message, Msg)
    assert message.name == "user" and message.role == "user"
    assert message.get_text_content() == "hello"


@pytest.mark.asyncio
async def test_agentscope_runner_rejects_blank_and_empty_reply() -> None:
    class NoReply:
        async def __call__(self, _message: Msg) -> None:
            return None

    runner = AgentScopeRunner(lambda _session, _toolkit: NoReply())
    with pytest.raises(ValueError):
        await runner.reply("s", " ", build_toolkit({}))
    with pytest.raises(RuntimeError, match="no message"):
        await runner.reply("s", "hello", build_toolkit({}))


@pytest.mark.asyncio
async def test_planner_generates_metric_task_and_stable_ids() -> None:
    planner = Planner()
    first = await planner.plan(make_request(request_id="stable"), "")
    second = await planner.plan(make_request(request_id="stable"), "")
    assert [task.instruction for task in first] == ["inspect_request", "query_account", "recommend_action"]
    assert [task.task_id for task in first] == [task.task_id for task in second]
    assert len({task.task_id for task in first}) == len(first)


@pytest.mark.asyncio
async def test_planner_rejects_duplicate_or_short_plan() -> None:
    with pytest.raises(ValueError, match="unique"):
        await Planner(lambda _text: ["same", "same"]).plan(make_request(), "")
    with pytest.raises(ValueError, match="at least two"):
        await Planner(lambda _text: ["only"]).plan(make_request(), "")


@pytest.mark.asyncio
async def test_easy_graph_path_and_compilation_cache() -> None:
    graph = make_graph()
    assert graph.build() is graph.build()
    service = AgentService(graph)
    result = await service.run(make_request(preferred_difficulty="easy", user_input="简答"))
    assert result.success and result.difficulty == "easy"
    assert [event.event for event in result.events] == ["context", "context", "token", "summary"]
    await service.close()


@pytest.mark.asyncio
async def test_normal_executor_runs_all_tasks_even_without_revisions() -> None:
    service = AgentService(make_graph(), timeout=2)
    result = await service.run(make_request(max_revisions=0))
    assert result.success and result.summary == "fake:inspect_request；fake:query_account；fake:recommend_action"
    assert [event.event for event in result.events].count("tool") == 2
    await service.close()


@pytest.mark.asyncio
async def test_revisor_adds_one_retry_and_honors_upper_bound() -> None:
    service = AgentService( make_graph(fail_tasks={"query_account"}), timeout=2)
    result = await service.run(make_request(max_revisions=1))
    retries = [event for event in result.events if event.event == "revision" and "retry" in event.data]
    assert result.success and len(retries) == 1
    assert "失败 1 项" in (result.summary or "")
    await service.close()


@pytest.mark.asyncio
async def test_graph_checkpointer_keeps_thread_state() -> None:
    graph = make_graph()
    service = AgentService(graph)
    request = make_request(request_id="thread-1", preferred_difficulty="easy", user_input="简答")
    await service.run(request)
    snapshot = graph.build().get_state({"configurable": {"thread_id": "thread-1"}})
    assert snapshot.values["summary"] == "fake:简答"
    await service.close()


@pytest.mark.asyncio
async def test_session_memory_pagination_returns_copy_and_clear() -> None:
    memory = SessionMemory()
    await memory.append("s", "user", "one")
    await memory.append("s", "assistant", "two")
    page = await memory.load("s", limit=1)
    assert page == ({"role": "assistant", "content": "two"},)
    page[0]["content"] = "changed"
    assert (await memory.load("s"))[-1]["content"] == "two"
    await memory.clear("s")
    assert await memory.load("s") == ()
    await memory.close()


@pytest.mark.asyncio
async def test_session_memory_rejects_blank_and_closed_calls() -> None:
    memory = SessionMemory()
    with pytest.raises(ValueError):
        await memory.append("s", "user", " ")
    with pytest.raises(ValueError):
        await memory.load(" ")
    with pytest.raises(ValueError):
        await memory.load("s", limit=0)
    await memory.close()
    with pytest.raises(RuntimeError):
        await memory.load("s")


@pytest.mark.asyncio
async def test_service_idempotency_and_history_restore() -> None:
    memory = SessionMemory()
    service = AgentService(make_graph(), memory)
    request = make_request(request_id="same", user_input="简答", preferred_difficulty="easy")
    first = await service.run(request)
    second = await service.run(request)
    assert first is second
    follow_up = await service.run(make_request(request_id="next", user_input="简答", preferred_difficulty="easy"))
    assert follow_up.events[0].data["history"] == 2
    await service.close()


class SlowAgent:
    async def __call__(self, message: Msg) -> Msg:
        await asyncio.sleep(0.1)
        return Msg(name="assistant", role="assistant", content=message.get_text_content())


@pytest.mark.asyncio
async def test_service_timeout_returns_error_envelope() -> None:
    graph = AgentGraph(Planner(), AgentScopeRunner(lambda _session, _toolkit: SlowAgent()), {"ad-1": {}})
    service = AgentService(graph, timeout=0.01)
    result = await service.run(make_request(preferred_difficulty="easy", user_input="简答"))
    assert not result.success and result.error == "TimeoutError"
    await service.close()


@pytest.mark.asyncio
async def test_service_cancellation_propagates() -> None:
    graph = AgentGraph(Planner(), AgentScopeRunner(lambda _session, _toolkit: SlowAgent()), {"ad-1": {}})
    service = AgentService(graph, timeout=1)
    task = asyncio.create_task(service.run(make_request(preferred_difficulty="easy", user_input="简答")))
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await service.close()


@pytest.mark.asyncio
async def test_service_converts_agent_exception_to_envelope() -> None:
    class BrokenAgent:
        async def __call__(self, _message: Msg) -> Msg:
            raise RuntimeError("secret traceback should not escape")

    graph = AgentGraph(Planner(), AgentScopeRunner(lambda _session, _toolkit: BrokenAgent()), {"ad-1": {}})
    result = await AgentService(graph).run(make_request(preferred_difficulty="easy", user_input="简答"))
    assert not result.success and result.error == "RuntimeError"


@pytest.mark.asyncio
async def test_stream_order_and_sse_encoding() -> None:
    service = AgentService(make_graph())
    events = [event async for event in service.stream(make_request())]
    assert [event.seq for event in events] == list(range(1, len(events) + 1))
    assert encode_sse(events[-1]).startswith("event: summary\ndata: ")
    assert encode_sse(events[-1]).endswith("\n\n")
    await service.close()


@pytest.mark.asyncio
async def test_stream_reuses_idempotent_result() -> None:
    service = AgentService(make_graph())
    request = make_request(request_id="stream-id")
    first = [event async for event in service.stream(request)]
    second = [event async for event in service.stream(request)]
    assert first == second
    await service.close()


@pytest.mark.asyncio
async def test_stream_failure_emits_safe_error_event() -> None:
    class BrokenAgent:
        async def __call__(self, _message: Msg) -> Msg:
            raise RuntimeError("internal details")

    graph = AgentGraph(Planner(), AgentScopeRunner(lambda _session, _toolkit: BrokenAgent()), {"ad-1": {}})
    service = AgentService(graph)
    events = [event async for event in service.stream(make_request(preferred_difficulty="easy", user_input="简答"))]
    assert events[-1].event == "error"
    assert events[-1].data == {"error": "RuntimeError"}
    await service.close()


@pytest.mark.asyncio
async def test_stream_cancellation_is_reclaimed_by_close() -> None:
    service = AgentService(make_graph())
    started = asyncio.Event()
    blocked = asyncio.Event()

    async def consume() -> None:
        async for _event in service.stream(make_request(request_id="cancel-stream")):
            started.set()
            await blocked.wait()

    task = asyncio.create_task(consume())
    await asyncio.wait_for(started.wait(), timeout=1)
    await service.close()
    with pytest.raises(asyncio.CancelledError):
        await task


async def api_client(app: FastAPI):
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
async def test_fastapi_auth_health_request_id_and_json() -> None:
    service = AgentService(make_graph())
    app = create_app(service, "secret")
    async with app.router.lifespan_context(app):
        async with await api_client(app) as client:
            assert (await client.get("/health/live")).json() == {"status": "ok"}
            assert (await client.get("/health/ready")).status_code == 200
            body = make_request(request_id=None, preferred_difficulty="easy", user_input="简答").model_dump()
            body["request_id"] = None
            unauthorized = await client.post("/v1/agent/runs", json=body)
            assert unauthorized.status_code == 401
            response = await client.post("/v1/agent/runs", json=body, headers={"x-api-key": "secret", "X-Request-ID": "http-1"})
            assert response.status_code == 200
            assert response.headers["X-Request-ID"] == "http-1"
            assert response.json()["request_id"] == "http-1"
    assert service.closed


@pytest.mark.asyncio
async def test_fastapi_bearer_and_failure_status_without_traceback() -> None:
    broken = AgentGraph(Planner(), AgentScopeRunner(lambda _session, _toolkit: None), {"ad-1": {}})  # type: ignore[arg-type]
    service = AgentService(broken)
    app = create_app(service, "secret")
    async with app.router.lifespan_context(app):
        async with await api_client(app) as client:
            body = make_request(preferred_difficulty="easy", user_input="简答").model_dump()
            response = await client.post("/v1/agent/runs", json=body, headers={"Authorization": "Bearer secret"})
            assert response.status_code == 502
            assert "traceback" not in response.text.lower()


@pytest.mark.asyncio
async def test_fastapi_stream_content_type_and_event_format() -> None:
    service = AgentService(make_graph())
    app = create_app(service, "secret")
    async with app.router.lifespan_context(app):
        async with await api_client(app) as client:
            response = await client.post(
                "/v1/agent/runs/stream",
                json=make_request().model_dump(),
                headers={"x-api-key": "secret"},
            )
            assert response.status_code == 200
            assert response.headers["content-type"].startswith("text/event-stream")
            assert "event: summary\n" in response.text
            assert response.text.endswith("\n\n")
