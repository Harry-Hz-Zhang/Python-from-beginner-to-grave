"""题目 39 参考测试：展示 fixture、参数化、AsyncMock 和 monkeypatch。

这是可以直接复制到题目目录的测试模板。每个 fixture 都只负责一件事，
``monkeypatch`` 由 pytest 自动在测试结束后恢复，避免污染其他用例。
"""

from __future__ import annotations

import os
from unittest.mock import AsyncMock

import pytest

from . import AgentService, FakeClock, FakeDirClient, assert_contract


@pytest.fixture
def fake_dir() -> FakeDirClient:
    """提供一个默认成功的上游 fake。"""

    return FakeDirClient(responses={"100": {"diagnosis": "healthy"}})


@pytest.fixture
def fake_clock() -> FakeClock:
    """每个测试获得独立时钟，避免时间相互影响。"""

    return FakeClock(initial=100.0)


@pytest.fixture
def service(fake_dir: FakeDirClient, fake_clock: FakeClock) -> AgentService:
    """组合被测服务；这就是依赖注入的最小形式。"""

    return AgentService(fake_dir, fake_clock)


@pytest.mark.asyncio
async def test_success_contract_and_upstream_payload(service: AgentService, fake_dir: FakeDirClient) -> None:
    """成功响应满足契约，并把正确 payload 交给上游。"""
    response = await service.run("100", "检查投放")
    assert_contract(response)
    assert response["data"] == {"diagnosis": "healthy"}
    assert fake_dir.calls == [{"advertiser_id": "100", "user_input": "检查投放"}]


@pytest.mark.parametrize("advertiser_id", ["", "abc", "1.2"])
@pytest.mark.asyncio
async def test_invalid_advertiser_does_not_call_upstream(
    advertiser_id: str, service: AgentService, fake_dir: FakeDirClient
) -> None:
    """非法 advertiser_id 直接返回错误，不产生上游调用。"""
    response = await service.run(advertiser_id, "检查")
    assert_contract(response)
    assert response["error"] == {"code": "INVALID_ARGUMENT", "message": "invalid request"}
    assert fake_dir.calls == []


@pytest.mark.asyncio
async def test_cache_returns_same_request_id(service: AgentService, fake_dir: FakeDirClient) -> None:
    """相同请求命中缓存，request_id 和上游调用次数保持稳定。"""
    first = await service.run("100", "检查")
    second = await service.run("100", "检查")
    assert first == second
    assert len(fake_dir.calls) == 1


@pytest.mark.asyncio
async def test_upstream_error_is_converted_to_envelope(fake_clock: FakeClock) -> None:
    """上游异常必须转换为统一失败 envelope。"""
    service = AgentService(FakeDirClient(error=RuntimeError("boom")), fake_clock)
    response = await service.run("100", "检查")
    assert_contract(response)
    assert response["error"] == {"code": "UPSTREAM_ERROR", "message": "boom"}


@pytest.mark.asyncio
async def test_async_mock_can_verify_await_count(fake_clock: FakeClock) -> None:
    """AsyncMock 可以验证异步 worker 的 await 参数和次数。"""
    client = AsyncMock()
    client.diagnose.return_value = {"diagnosis": "mocked"}
    service = AgentService(client, fake_clock)
    response = await service.run("100", "检查")
    assert response["success"] is True
    client.diagnose.assert_awaited_once_with({"advertiser_id": "100", "user_input": "检查"})


def test_monkeypatch_isolated(monkeypatch: pytest.MonkeyPatch) -> None:
    """monkeypatch 设置的环境变量只在当前测试生命周期内存在。"""
    monkeypatch.setenv("EXERCISE_MODE", "test")
    assert os.environ["EXERCISE_MODE"] == "test"
