"""题目 39 参考答案入口。

测试题的重点不是生产代码数量，而是能否用 fixture、fake、AsyncMock、
monkeypatch 和契约断言把边界行为验证清楚。本文件只重导出被测对象。
"""

try:
    from .contracts import assert_contract
    from .fakes import FakeClock, FakeDirClient
    from .service import AgentService
except ImportError:  # pragma: no cover - 允许 python solution.py
    from contracts import assert_contract
    from fakes import FakeClock, FakeDirClient
    from service import AgentService

__all__ = ["AgentService", "FakeClock", "FakeDirClient", "assert_contract"]


def smoke_contract() -> None:
    """入口级最小契约自检，完整行为仍交给 pytest fixture。"""

    client = FakeDirClient()
    service = AgentService(client, FakeClock())
    assert callable(service.run)
    assert isinstance(client.calls, list)


def demo() -> None:
    """这里只做导入 smoke；完整行为应写到 pytest 测试中。"""

    assert callable(assert_contract)


if __name__ == "__main__":
    demo()
