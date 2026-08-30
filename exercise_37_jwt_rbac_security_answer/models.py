"""题目 37 的安全领域模型。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    """通过 JWT 验证后的最小身份信息。

    ``frozenset`` 保证角色集合不可被请求处理代码悄悄修改；权限判断只依赖
    这个经过验证的对象，不从请求 body 读取角色。
    """

    subject: str
    roles: frozenset[str]
    expires_at: int


class AuthError(Exception):
    """面向调用方的安全错误，不包含 token 或 secret。"""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)
