"""题目 39 参考答案包：fake、业务服务和响应契约分文件维护。"""

from .contracts import assert_contract
from .fakes import FakeClock, FakeDirClient
from .service import AgentService
from .solution import smoke_contract

__all__ = ["AgentService", "FakeClock", "FakeDirClient", "assert_contract", "smoke_contract"]
