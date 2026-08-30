"""题目 39 的被测 AgentService。"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from typing import Protocol

try:
    from .fakes import FakeClock
except ImportError:  # pragma: no cover - 直接脚本运行兼容
    from fakes import FakeClock


class DirClient(Protocol):
    """上游客户端最小协议，真实 client 与 fake 都可实现。"""

    async def diagnose(self, payload: Mapping[str, object]) -> dict[str, object]:
        """执行一次上游诊断；fake 和真实客户端都遵守此协议。"""
        ...


class AgentService:
    """校验输入、调用上游，并缓存同一请求的稳定结果。"""

    def __init__(self, dir_client: DirClient, clock: FakeClock) -> None:
        self.dir_client = dir_client
        self.clock = clock
        self._cache: dict[tuple[str, str], dict[str, object]] = {}

    def _request_id(self, advertiser_id: str, user_input: str) -> str:
        """用输入和 fake 时间生成可重复的短 request_id。"""

        digest = hashlib.sha256(f"{advertiser_id}:{user_input}:{self.clock.now()}".encode()).hexdigest()[:16]
        return f"req-{digest}"

    async def run(self, advertiser_id: str, user_input: str) -> dict[str, object]:
        """执行一次诊断；非法参数不会触碰上游。"""

        request_id = self._request_id(advertiser_id, user_input)
        if not advertiser_id.isdigit() or not user_input.strip() or len(user_input) > 2000:
            return {
                "success": False,
                "request_id": request_id,
                "error": {"code": "INVALID_ARGUMENT", "message": "invalid request"},
            }
        key = (advertiser_id, user_input)
        cached = self._cache.get(key)
        if cached is not None:
            return dict(cached)
        try:
            data = await self.dir_client.diagnose({"advertiser_id": advertiser_id, "user_input": user_input})
        except Exception as error:  # noqa: BLE001 - 统一转换上游异常
            return {
                "success": False,
                "request_id": request_id,
                "error": {"code": "UPSTREAM_ERROR", "message": str(error)},
            }
        response = {"success": True, "request_id": request_id, "data": data}
        self._cache[key] = dict(response)
        return response
