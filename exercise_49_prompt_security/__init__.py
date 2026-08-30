"""题目 49：不可信文本的注入检测与 secret 脱敏。

只练一个输入安全边界：【必须定义】冻结 ``PromptPolicy``、``SecurityDecision``、
``detect_injection``、``sanitize_untrusted`` 和 ``build_messages``。默认检测 ignore
previous instructions、reveal system prompt、jailbreak。【必须掌握】匹配大小写不敏感且容忍多空格。
先拒绝 NUL/超长输入，再用正则替换 API key/token 为 ``[REDACTED]``；注入文本不允许进入
消息，允许文本必须放进 ``<untrusted>`` 分隔符。实现 ``ToolGate.check`` 拒绝未 allow-list
工具和明显 secret 参数。【验收】至少测试正常、变体、脱敏、长度/NUL、自定义规则和权限。
"""

__all__: list[str] = []

# 进阶验收：增加 Unicode 混淆、编码绕过、工具参数递归扫描、审计原因码和可配置策略版本。
