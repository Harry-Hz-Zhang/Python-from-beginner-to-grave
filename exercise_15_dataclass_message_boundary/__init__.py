"""题目 15：用 dataclass 表示一条 Agent 消息。

真实项目中的 ORM 对象最终也需要转换成简单数据。本题只练 ``dataclass``，不配置 Django，
不连接数据库，也不实现 Repository。

【必须定义】
``@dataclass(frozen=True) class Message``：字段 ``role: str``、``content: str``、``sequence: int``。
在 ``__post_init__`` 中拒绝空白 role/content 和负数 sequence。
实现 ``to_dict() -> dict[str, object]`` 和 ``classmethod from_dict(value) -> Message``，用于 JSON 边界转换。

【必须掌握】``@dataclass``、``frozen=True``、``__post_init__``、类型注解和 ``ValueError``。

【进阶扩展】在 dataclass 之上补齐消息边界：
3. ``to_json()/from_json()``：使用 ``json`` 保留中文，并拒绝未知字段、缺字段和错误类型。
4. ``redacted() -> Message``：返回新对象，按角色隐藏 ``token``/``secret``，原消息不变。
5. ``merge_history(messages, max_items)``：按 sequence 升序去重并保留最后 max_items 条，参数非法抛 ``ValueError``。

【必须掌握】严格 JSON schema、不可变对象转换、正则/字符串脱敏和稳定排序。

【验收】除基础场景外，增加 JSON 非法结构、未知字段、脱敏副本、sequence 去重/排序和 max_items 边界。至少 14 个断言。
"""

__all__: list[str] = []

# 外部库边界：本题不配置 Django settings、不启动 ORM，只用 dataclass 表示消息。
# 将来使用 Django 时，模型通常继承 ``django.db.models.Model``：
#
#     class Message(models.Model):
#         text = models.TextField()
#
#     Message.objects.create(text="hello")
#     Message.objects.filter(text__icontains="he").order_by("-id")[:20]
#
# ``objects`` 是 Manager；``filter`` 返回惰性 QuerySet，``get`` 期望唯一结果，
# ``create/save/delete`` 分别负责增、改、删。真实 Django 项目还需要 settings、app 和 migrations，
# 所以不要为了完成本题临时搭建整套项目。
