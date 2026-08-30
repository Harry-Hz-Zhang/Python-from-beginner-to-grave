"""题目 37 参考答案包：把 JWT、主体模型和 Web 框架依赖边界拆开。"""

from .dependencies import auth_dependency, require_roles
from .jwt_service import decode_token, encode_token
from .models import AuthError, Principal
from .solution import authorize

__all__ = ["AuthError", "Principal", "auth_dependency", "authorize", "decode_token", "encode_token", "require_roles"]
