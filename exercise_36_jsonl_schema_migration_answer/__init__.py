"""题目 36 参考答案包。

文件职责：

* :mod:`models` 保存事件数据类和格式异常；
* :mod:`codec` 负责 JSON 编解码与 V1→V2 迁移；
* :mod:`storage` 负责惰性读取和原子写入；
* :mod:`solution` 提供统一导入入口。
"""

from .codec import parse_event, serialize_event
from .models import AgentEventV1, AgentEventV2, EventFormatError
from .solution import validate_stream
from .storage import read_jsonl, write_jsonl

__all__ = [
    "AgentEventV1",
    "AgentEventV2",
    "EventFormatError",
    "parse_event",
    "read_jsonl",
    "serialize_event",
    "validate_stream",
    "write_jsonl",
]
