"""题目 37 的 HS256 JWT 签发与验证。"""

from __future__ import annotations

from collections.abc import Mapping

import jwt

try:
    from .models import AuthError, Principal
except ImportError:  # pragma: no cover - 直接脚本运行兼容
    from models import AuthError, Principal


def _unauthenticated() -> AuthError:
    """统一构造不泄露细节的认证失败。"""

    return AuthError("UNAUTHENTICATED", "invalid or expired credentials")


def encode_token(principal: Principal, secret: str, now: int) -> str:
    """使用 PyJWT 签发 HS256 token。

    密码学由 PyJWT 完成；本函数只负责把领域对象映射成 claims，并固定算法
    名称，避免调用者误传 ``none`` 等不安全算法。
    """

    if not secret or not principal.subject:
        raise ValueError("secret and subject are required")
    claims = {
        "sub": principal.subject,
        "roles": sorted(principal.roles),
        "iat": now,
        "exp": principal.expires_at,
    }
    return str(jwt.encode(claims, secret, algorithm="HS256"))


def _claims_mapping(value: object) -> Mapping[str, object]:
    """把 PyJWT 返回值收窄为字符串键映射。"""

    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise _unauthenticated()
    return value


def decode_token(token: str, secret: str, now: int, leeway: int = 0) -> Principal:
    """验证签名、算法和时间 claims，并返回可信 Principal。"""

    if not token or not secret or leeway < 0:
        raise _unauthenticated()
    try:
        # 关闭 PyJWT 对真实系统时间的检查，改用题目注入的 ``now``，测试才可确定。
        decoded: object = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            options={"require": ["sub", "roles", "exp", "iat"], "verify_exp": False, "verify_iat": False},
        )
        claims = _claims_mapping(decoded)
        subject = claims.get("sub")
        roles = claims.get("roles")
        expires_at = claims.get("exp")
        issued_at = claims.get("iat")
        if (
            not isinstance(subject, str)
            or not subject
            or not isinstance(roles, list)
            or not all(isinstance(role, str) for role in roles)
            or isinstance(expires_at, bool)
            or not isinstance(expires_at, int)
            or isinstance(issued_at, bool)
            or not isinstance(issued_at, int)
            or now >= expires_at + leeway
            or issued_at > now + leeway
        ):
            raise _unauthenticated()
        return Principal(subject, frozenset(roles), expires_at)
    except AuthError:
        raise
    except (jwt.PyJWTError, TypeError, ValueError) as error:
        raise _unauthenticated() from error
