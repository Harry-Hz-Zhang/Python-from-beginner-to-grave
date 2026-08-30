"""题目 09 参考答案：分层环境变量与不可变服务配置。"""

import os
from collections.abc import Mapping
from dataclasses import dataclass


def _source(environ: Mapping[str, str] | None) -> Mapping[str, str]:
    return os.environ if environ is None else environ


def read_int(
    name: str, default: int, environ: Mapping[str, str] | None = None
) -> int:
    """读取 name 并转换为 int。"""

    value = _source(environ).get(name)
    return default if value is None else int(value)


def read_bool(
    name: str, default: bool, environ: Mapping[str, str] | None = None
) -> bool:
    """读取常见文本形式的布尔值。"""

    value = _source(environ).get(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    raise ValueError(f"invalid boolean: {value}")


@dataclass(frozen=True, slots=True)
class ServiceConfig:
    """解析后的服务配置，避免运行时被意外修改。"""

    host: str
    port: int
    debug: bool
    workers: int
    origins: tuple[str, ...]


def load_config(environ: Mapping[str, str] | None = None) -> ServiceConfig:
    """从显式环境映射加载配置，不在 import 时读取系统环境。"""

    source = _source(environ)
    profile = source.get("PROFILE", "local").strip().lower()
    if profile not in {"local", "test", "production"}:
        raise ValueError("invalid profile")
    host = source.get("HOST", "127.0.0.1").strip() or "127.0.0.1"
    port = read_int("PORT", 8000, source)
    workers = read_int("WORKERS", 1, source)
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535")
    if workers < 1:
        raise ValueError("workers must be positive")
    origins = tuple(item.strip() for item in source.get("ORIGINS", "").split(",") if item.strip())
    if profile == "production" and not origins:
        raise ValueError("production requires origins")
    return ServiceConfig(host, port, read_bool("DEBUG", False, source), workers, origins)


if __name__ == "__main__":
    values = {"PORT": "9000", "DEBUG": "YES"}
    assert read_int("PORT", 8080, values) == 9000
    assert read_bool("DEBUG", False, values) is True
    assert read_int("MISSING", 8080, values) == 8080
    assert read_bool("MISSING", False, values) is False
    assert read_bool("DEBUG", False, {"DEBUG": " no "}) is False
    assert load_config({"PORT": "9000", "WORKERS": "2", "ORIGINS": "a, b"}).origins == ("a", "b")
