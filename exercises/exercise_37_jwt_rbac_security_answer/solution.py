"""题目 37 参考答案入口。"""

from __future__ import annotations

import time

try:
    from .dependencies import auth_dependency, require_roles
    from .jwt_service import decode_token, encode_token
    from .models import AuthError, Principal
except ImportError:  # pragma: no cover - 允许 python solution.py
    from dependencies import auth_dependency, require_roles
    from jwt_service import decode_token, encode_token
    from models import AuthError, Principal

__all__ = ["AuthError", "Principal", "auth_dependency", "decode_token", "encode_token", "require_roles"]


def authorize(authorization: str | None, secret: str, required: frozenset[str], now: int) -> Principal:
    """组合 Bearer 解析与 all-of 角色检查，便于 FastAPI dependency 复用。"""

    if authorization is None:
        raise AuthError("UNAUTHENTICATED", "missing authorization")
    scheme, separator, token = authorization.partition(" ")
    if scheme != "Bearer" or not separator or not token or " " in token:
        raise AuthError("UNAUTHENTICATED", "invalid authorization scheme")
    principal = decode_token(token, secret, now)
    require_roles(principal, required)
    return principal


def demo() -> None:
    """验证签发、验证和角色校验主链路。"""

    now = int(time.time())
    principal = Principal("user-1", frozenset({"reader"}), now + 60)
    secret = "s" * 32
    token = encode_token(principal, secret, now)
    assert decode_token(token, secret, now).subject == "user-1"
    require_roles(principal, frozenset({"reader"}))


if __name__ == "__main__":
    demo()
