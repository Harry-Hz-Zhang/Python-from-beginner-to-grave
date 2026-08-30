"""题目 35：用 argparse 解析三个 CLI 参数。

命令行程序先学参数解析。本题只练 ``argparse`` 和一个不可变设置对象，不实现 worker、signal、
logging 配置或 asyncio 生命周期。

【必须定义】
``@dataclass(frozen=True) class Settings``：字段 ``session_id: str``、``limit: int = 20``、
``json_output: bool = False``；``parse_args(argv: Sequence[str]) -> Settings`` 解析
``--session-id``、``--limit`` 和 ``--json``，limit 小于 1 由 argparse 拒绝。

【必须掌握】``argparse.ArgumentParser``、``add_argument``、``store_true``、dataclass 和列表参数。

【验收】默认 limit、显式 limit、json 开关、缺少 session-id 和非法 limit。至少 6 个断言。

【进阶扩展】补齐可运行 CLI：新增 ``--verbose``、``--json``、``--timeout``，实现可取消 ``Worker``、SIGINT/SIGTERM cleanup，
退出码 0/1/130 分别表示成功、业务失败和用户取消；日志不得输出 secret。

先运行 ``parse_args(["--session-id", "s1"])``，再用 fake worker 验证 main 的退出码、JSON 输出和 signal 清理。
"""

__all__: list[str] = []
