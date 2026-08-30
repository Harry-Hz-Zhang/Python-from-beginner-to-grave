"""题目 09：从环境变量读取一个整数配置。

服务配置经常来自环境变量。本题只练字符串转整数和默认值，不做多层合并、frozen dataclass
或 profile 系统。

【必须定义】
``read_int(name: str, default: int, environ: Mapping[str, str] | None = None) -> int``：从 environ
读取 name；不存在时返回 default；存在但不是整数时抛 ``ValueError``。environ 为空时使用 ``os.environ``。
``read_bool(name: str, default: bool, environ: Mapping[str, str] | None = None) -> bool``：接受
``true/false``、``1/0``、``yes/no``（忽略大小写），非法值抛 ``ValueError``。

【必须掌握】``os.environ``、``Mapping``、``int()``、默认参数和异常。

【进阶扩展】新增不可变配置对象：
3. ``@dataclass(frozen=True) class ServiceConfig``：字段 ``host``、``port``、``debug``、``workers``、``origins``。
4. ``load_config(environ) -> ServiceConfig``：复用 ``read_int/read_bool``，解析逗号分隔 origins，校验 workers>0；
   ``production`` 环境的 origins 不能为空。

【必须掌握】``dataclass(frozen=True)``、配置分层、逗号分隔清理和不在 import 时读取环境变量。

【验收】除基础场景外，增加完整配置、默认值、空 origins、非法 workers、不可变性和自定义映射。至少 14 个断言。
"""

__all__: list[str] = []
