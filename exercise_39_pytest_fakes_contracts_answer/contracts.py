"""题目 39 的统一响应契约断言。"""

from __future__ import annotations

from collections.abc import Mapping


def assert_contract(response: Mapping[str, object]) -> None:
    """验证成功/失败 envelope 的互斥字段，失败时给出明确断言消息。"""

    assert isinstance(response.get("success"), bool), "response.success must be bool"
    assert isinstance(response.get("request_id"), str) and response["request_id"], "request_id is required"
    success = response["success"]
    if success:
        assert "data" in response and "error" not in response, "success response must contain data only"
    else:
        assert "error" in response and "data" not in response, "failure response must contain error only"
        assert isinstance(response["error"], Mapping), "error must be an object"
