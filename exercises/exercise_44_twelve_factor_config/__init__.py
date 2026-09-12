"""题目 44：纯函数配置加载与 secret 脱敏。

只练环境变量到不可变配置的转换，不做框架集成。【必须定义】冻结 ``AppConfig``（profile、
host、port、api_key、debug）、``load_config(env: Mapping[str, str])`` 和
``redacted_config(config)``。profile 仅允许 local/test/production；端口范围 1–65535；
production 缺少 API key 必须报错；布尔值接受 true/false、1/0、yes/no。【必须掌握】加载函数不得
在 import 时读取环境，脱敏结果和 ``repr`` 都不能出现明文 key。【验收】至少测试默认值、非法
profile/端口、生产密钥和布尔转换。
"""

__all__: list[str] = []

# 进阶验收：增加 .env 覆盖优先级、配置 diff、密钥轮换提示和 production 只读字段。
