"""题目 03：用生成器逐行读取文本。

Agent 日志通常一行一条消息。本题只练 ``yield``，不做增量解析、缓存或日志格式推断。

【必须定义】
``non_empty_lines(text: str) -> Iterator[str]``：逐行读取 ``text``，去掉首尾空白，跳过空行，
按原顺序逐个 ``yield`` 非空行。不能先把结果拼成一个列表再返回。
``numbered_lines(text: str) -> Iterator[tuple[int, str]]``：在同样的基础上返回原始行号（从 1 开始）。

建议先写普通 ``for`` 循环，再把原本的 ``result.append(line)`` 改成 ``yield line``；这就是本题唯一的新语法。

【必须掌握】``str.splitlines()``、``for`` 循环、生成器函数、``yield``、``Iterator[str]``。

【验收】空文本、只有空行、普通文本、保留顺序、中文内容和行号。至少 7 个断言。
"""

__all__: list[str] = []
