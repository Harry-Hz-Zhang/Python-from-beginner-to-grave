"""题目 26：截断过长的对话历史。

上下文窗口有限，最简单的压缩就是保留末尾字符。本题不做正则、代码块识别或 token 计算。

【必须定义】
``keep_tail(text: str, max_chars: int) -> str``：长度不超过上限时原样返回；超过上限时返回最后
max_chars 个字符；max_chars 小于 0 抛 ``ValueError``。
``compress_history(parts: Iterable[str], max_chars: int) -> str``：用换行连接 parts 后复用 keep_tail。

注意 Python 字符串切片已经能正确处理中文字符，本题不要求你计算 token，也不要求保留开头的摘要标记。

可以先写 ``text[-3:]`` 的小例子，再把数字换成 max_chars；理解切片后实现就只剩一个条件判断。

【必须掌握】字符串切片、``len``、边界判断和 ``ValueError``。

【进阶扩展】新增按消息结构压缩：``Message(role, content)``、``compress_messages(messages, max_chars)``，
优先保留 system 消息与最新 user/assistant 对；超过预算时用 ``[...N messages omitted...]`` 摘要标记。
【验收】增加消息边界、system 保留、预算精确、中文和非法角色。至少 12 个断言。
"""

__all__: list[str] = []
