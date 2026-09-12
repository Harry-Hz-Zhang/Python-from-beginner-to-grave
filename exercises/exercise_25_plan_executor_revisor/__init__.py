"""题目 25：按顺序执行一个简单计划。

把任务拆成列表后逐个执行，是 Agent 计划器的最小模型。本题不做递归任务、复盘、重试或状态机。

【必须定义】
``run_plan(tasks: list[str], execute: Callable[[str], str]) -> list[str]``：按列表顺序调用 execute，
收集并返回结果；tasks 为空返回空列表；execute 的异常直接传播。
``run_plan_safe(tasks: list[str], execute: Callable[[str], str]) -> tuple[list[str], list[str]]``：
   继续执行全部任务，成功结果放入第一项，异常消息放入第二项。

建议用一个 ``lambda task: task.upper()`` 作为 fake execute；先验证一个任务，再扩展到列表，避免一开始引入状态类。

本题的重点是理解“把函数当参数传入”，不是设计一个通用调度器；保持实现短小即可。

【必须掌握】列表、``for``、可调用对象、列表推导式和异常传播。

【进阶扩展】新增 ``PlanStep``、``run_plan_retry`` 和 ``revise_plan``：每步可配置 retries，失败后记录错误并继续；
``revise_plan`` 根据失败名称返回新任务列表，禁止重复 revision，结果 envelope 包含成功、失败和 attempts。
【验收】增加按步重试、失败继续、复盘替换、重复任务和 attempts 统计。至少 12 个断言。
"""

__all__: list[str] = []
