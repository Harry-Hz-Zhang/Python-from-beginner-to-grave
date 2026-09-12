"""题目 44 参考答案。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class AppConfig:
    """不可变配置；api_key 不出现在 repr。"""

    profile: str = "local"
    host: str = "127.0.0.1"
    port: int = 8080
    api_key: str = field(default="", repr=False)
    debug: bool = False


def _bool(value: str) -> bool:
    value = value.strip().lower()
    if value in {"1", "true", "yes"}:
        return True
    if value in {"0", "false", "no"}:
        return False
    raise ValueError("APP_DEBUG must be true/false")


def load_config(env: Mapping[str, str]) -> AppConfig:
    profile = env.get("APP_PROFILE", "local").strip().lower()
    if profile not in {"local", "test", "production"}:
        raise ValueError("invalid profile")
    try:
        port = int(env.get("APP_PORT", "8080"))
    except ValueError as error:
        raise ValueError("APP_PORT must be an integer") from error
    if not 1 <= port <= 65535:
        raise ValueError("APP_PORT out of range")
    key = env.get("APP_API_KEY", "").strip()
    if profile == "production" and not key:
        raise ValueError("APP_API_KEY is required")
    return AppConfig(
        profile,
        env.get("APP_HOST", "127.0.0.1").strip() or "127.0.0.1",
        port,
        key,
        _bool(env.get("APP_DEBUG", "false")),
    )


def redacted_config(config: AppConfig) -> dict[str, object]:
    return {
        "profile": config.profile,
        "host": config.host,
        "port": config.port,
        "api_key": "***" if config.api_key else "",
        "debug": config.debug,
    }


def config_diff(left: AppConfig, right: AppConfig) -> dict[str, tuple[object, object]]:
    """返回配置差异，api_key 只报告是否变化。"""

    fields = ("profile", "host", "port", "api_key", "debug")
    result: dict[str, tuple[object, object]] = {}
    for field_name in fields:
        first, second = getattr(left, field_name), getattr(right, field_name)
        if first != second:
            result[field_name] = ("***", "***") if field_name == "api_key" else (first, second)
    return result


if __name__ == "__main__":
    config = load_config({})
    assert redacted_config(config)["api_key"] == ""
