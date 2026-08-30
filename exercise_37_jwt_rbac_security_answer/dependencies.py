"""题目 37 的认证头解析和 RBAC 边界。"""

from __future__ import annotations

try:
    from .jwt_service import decode_token
    from .models import AuthError, Principal
except ImportError:  # pragma: no cover - 直接脚本运行兼容
    from jwt_service import decode_token
    from models import AuthError, Principal


def require_roles(principal: Principal, required: frozenset[str]) -> None:
    """要求主体包含全部角色，采用最小权限的 all-of 语义。"""

    if not required <= principal.roles:
        raise AuthError("FORBIDDEN", "insufficient role")


def auth_dependency(authorization: str | None, secret: str) -> Principal:
    """解析 ``Authorization: Bearer <token>``，再交给 JWT 验证器。

    该函数故意不依赖 FastAPI 类型，既可以直接单测，也可以在 FastAPI 中用
    ``Depends`` 包一层；这样安全核心不会和 Web 框架耦合。
    """

    if authorization is None:
        raise AuthError("UNAUTHENTICATED", "missing authorization")
    scheme, separator, token = authorization.partition(" ")
    if scheme != "Bearer" or not separator or not token or " " in token:
        raise AuthError("UNAUTHENTICATED", "invalid authorization scheme")
    # 生产应用应从请求上下文传入当前时间；这里保持题目签名不变，使用标准时间。
    import time

    return decode_token(token, secret, int(time.time()))
