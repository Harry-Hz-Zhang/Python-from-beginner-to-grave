"""题目 35 的命令行设置数据类。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """解析后的不可变配置，避免 worker 运行中被参数对象修改。"""

    session_id: str
    limit: int
    verbose: bool
    json_output: bool
    timeout: float = 30.0
