"""题目 29：复制字典并隐藏敏感字段。

传给子 Agent 前经常要移除 token。本题只做一层字典复制，不做递归、并发或字段策略系统。

【必须定义】
``sanitize(data: Mapping[str, object], hidden: Iterable[str] = ("token", "secret")) -> dict[str, object]``：
返回新字典，把 key 在 hidden 中的值替换为 ``"***"``；原 data 不得改变。
``sanitize_nested(data: Mapping[str, object], hidden: Iterable[str] = ("token", "secret"))``：递归处理字典和列表中的嵌套值。

本题明确只处理第一层 key；嵌套字典、列表和大小写策略留给后面的综合题，不要提前写递归函数。

先用 ``dict(data)`` 验证复制语义，再写字典推导式；隐藏字段集合可以在函数开头转换一次。

【必须掌握】``Mapping``、``Iterable``、字典推导式、``in`` 和浅复制。

【进阶扩展】新增策略对象 ``SanitizePolicy``：大小写不敏感匹配 token/secret/password/api_key，支持最大深度和字符串截断；
``sanitize_nested`` 处理 tuple/set，并返回 JSON 可序列化结构，循环引用抛 ``ValueError``。
【验收】增加大小写、深度、长度、循环引用、tuple/set 和原对象隔离。至少 14 个断言。
"""

__all__: list[str] = []
