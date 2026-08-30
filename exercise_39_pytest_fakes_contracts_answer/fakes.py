"""题目 39 的可控 fake 依赖。"""

from __future__ import annotations

from collections.abc import Mapping


class FakeDirClient:
    """记录调用参数，并按 advertiser_id 返回预设结果。"""

    def __init__(
        self,
        responses: Mapping[str, Mapping[str, object]] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.responses = dict(responses or {})
        self.error = error
        self.calls: list[dict[str, object]] = []

    async def diagnose(self, payload: Mapping[str, object]) -> dict[str, object]:
        """记录一次诊断；配置 error 时模拟上游失败。"""

        request = dict(payload)
        self.calls.append(request)
        if self.error is not None:
            raise self.error
        advertiser_id = request.get("advertiser_id")
        response = self.responses.get(str(advertiser_id))
        return dict(response or {"diagnosis": "ok", "advertiser_id": advertiser_id})


class FakeClock:
    """可手工推进的单调时钟，避免测试依赖真实 sleep。"""

    def __init__(self, initial: float = 0.0) -> None:
        self._value = initial

    def now(self) -> float:
        """返回当前 fake 时间。"""

        return self._value

    def advance(self, seconds: float) -> None:
        """推进时间；禁止倒退，便于发现测试中的时序错误。"""

        if seconds < 0:
            raise ValueError("seconds must be non-negative")
        self._value += seconds
