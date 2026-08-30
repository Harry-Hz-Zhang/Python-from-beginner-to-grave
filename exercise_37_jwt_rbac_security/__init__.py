"""题目 37：JWT 鉴权、角色权限和安全错误。

背景：Agent API 既可能使用 API key，也可能使用 JWT。请实现一个最小 HS256 JWT 验证层；测试使用固定密钥，
不接真实身份系统。不要自行实现密码学算法，使用已安装的 PyJWT。

【必须定义】
1. `@dataclass(frozen=True) class Principal`：`subject: str`、`roles: frozenset[str]`、`expires_at: int`。
2. `class AuthError(Exception)`：字段 `code: str`、`message: str`，不得在 message 中回显 token。
3. `encode_token(principal: Principal, secret: str, now: int) -> str`：HS256，claims 至少 `sub`、`roles`、`iat`、`exp`，有效期由 expires_at 决定。
4. `decode_token(token: str, secret: str, now: int, leeway: int = 0) -> Principal`：校验签名、算法、sub、roles、exp、iat；过期/格式/签名错误统一为 AuthError(code="UNAUTHENTICATED")。
5. `require_roles(principal: Principal, required: frozenset[str]) -> None`：缺任一角色抛 AuthError(code="FORBIDDEN")。
6. `auth_dependency(authorization: str | None, secret: str) -> Principal`：只接受 `Bearer <token>`，拒绝其他 scheme。

【必须掌握】JWT claims、过期时间、dataclass、frozenset、异常分层、FastAPI dependency 边界、最小权限原则。
不要把 token、secret 写日志；不要接受 `alg=none`；不要把角色从请求 body 读取。

【验收】签发/验证；过期；leeway；错误签名；错误算法；缺 sub/roles；Bearer 格式；角色通过/拒绝；错误不泄漏敏感信息。至少 12 个测试。

【建议目录】`models.py` 定义 `Principal/AuthError`；`jwt_service.py` 只处理 PyJWT；`dependencies.py` 处理 Bearer
头和角色判断；`solution.py` 重导出。关键语法：`frozenset[str]` 表示不可变角色集；
`jwt.decode(token, secret, algorithms=["HS256"])` 固定允许算法；`required <= principal.roles` 表示 all-of 权限。
"""

__all__: list[str] = []

# 进阶验收：增加 audience/issuer 校验、密钥轮换 kid、权限缓存过期和 Authorization 头大小写边界。

# ============================================================================
# PyJWT 入门（安装包名 PyJWT，代码导入名 jwt）
# ============================================================================
# 不要自己实现签名算法；让 PyJWT 完成 HMAC，业务代码只组装 claims 和处理异常：
#
#     import jwt
#     token = jwt.encode(
#         {"sub": "user-1", "roles": ["admin"], "iat": now, "exp": now + 3600},
#         secret,
#         algorithm="HS256",
#     )
#     claims = jwt.decode(token, secret, algorithms=["HS256"], leeway=0)
#
# - ``encode(payload, key, algorithm)`` 返回 token 字符串；payload 是 claims 字典。
# - ``decode(token, key, algorithms=[...], leeway=0)`` 校验签名、算法和 exp/iat 等时间字段。
# - 本题常见 claims：sub（主体）、roles（角色）、iat（签发时间）、exp（过期时间）。
# - 必须固定 ``algorithms=["HS256"]``，不能信任 token 自带算法，也不能接受 alg=none。
# - ``ExpiredSignatureError``、``InvalidSignatureError`` 等都继承 ``PyJWTError``；
#   到业务边界应统一转换为 AuthError，错误信息不能回显 token 或 secret。
