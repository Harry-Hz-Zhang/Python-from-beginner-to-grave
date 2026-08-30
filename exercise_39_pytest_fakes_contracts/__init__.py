"""题目 39：为上游服务编写可维护的 fake、fixture 和契约测试。

本题专门训练测试工程：pytest fixture、monkeypatch、Mock/AsyncMock、参数化和契约断言。交付 `solution.py`、
`test_solution.py`；不要连接真实服务。

【必须定义】
1. `class FakeDirClient`：记录 `calls: list[dict[str, object]]`；async `diagnose(payload) -> dict[str, object]`；可配置 `responses` 和 `error`。
2. `class FakeClock`：`now() -> float`、`advance(seconds: float) -> None`。
3. `class AgentService`：构造 `dir_client`、`clock`；async `run(advertiser_id: str, user_input: str) -> dict[str, object]`；
   缓存 request_id 生成、上游错误转换和调用参数校验。
4. `assert_contract(response: Mapping[str, object]) -> None`：断言统一响应至少含 `success`、`request_id`，成功/失败字段互斥。
5. 测试必须使用 fixture：`fake_dir`、`fake_clock`、`service`；至少一个 `@pytest.mark.parametrize`；至少一个 `AsyncMock`；
   至少一个 `monkeypatch` 修改环境变量并在测试后恢复。

【必须掌握】pytest fixture scope、yield fixture、monkeypatch、Mock/AsyncMock、参数化、断言消息、fake 与 mock 的区别、契约测试。
不要把测试写成只断言 `status_code == 200`；要检查上游是否被正确调用以及错误 envelope。

【验收】上游成功/异常；参数非法不调用上游；request_id 稳定；缓存命中；参数化多个 advertiser；异步 mock await 次数；环境变量隔离。至少 12 个测试。

【建议目录】`fakes.py` 放 `FakeDirClient/FakeClock`；`service.py` 放 `AgentService`；`contracts.py` 放
`assert_contract`；`solution.py` 只做导出。关键语法：`@pytest.fixture` 注入依赖；`monkeypatch.setenv("NAME", "value")`
自动恢复环境；`AsyncMock.assert_awaited_once()` 检查异步调用；`@pytest.mark.parametrize` 复用同一断言。
"""

__all__: list[str] = []

# 进阶验收：增加 property-based 风格参数化、超时 fake、契约版本兼容和覆盖率门禁说明。

# ============================================================================
# pytest / pytest-asyncio 入门（只用于测试）
# ============================================================================
#
#     import pytest
#
#     @pytest.fixture
#     def fake_clock():
#         return FakeClock()
#
#     @pytest.mark.parametrize("advertiser_id", ["a", "b"])
#     async def test_run(service, advertiser_id):
#         ...
#
# - ``@pytest.fixture`` 声明可注入依赖；yield fixture 可在 yield 后释放资源。
# - ``@pytest.mark.parametrize("name", values)`` 用多组输入复用同一测试。
# - ``monkeypatch.setenv/unsetenv`` 临时修改环境变量，测试结束自动恢复。
# - ``pytest-asyncio`` 让测试函数可以 async；``AsyncMock`` 来自标准库 unittest.mock，
#   用 ``assert_awaited_once()`` 检查异步调用次数。pytest 不应连接真实网络或数据库。
