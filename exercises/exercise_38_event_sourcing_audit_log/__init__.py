"""题目 38：用事件溯源记录 Agent 任务状态和审计日志。

背景：计划任务状态变化必须可追溯。请实现内存 EventStore、聚合重放和幂等 event_id；不接数据库。

【必须定义】
1. `@dataclass(frozen=True) class DomainEvent`：`event_id`、`aggregate_id`、`event_type`、`payload`、`version`、`created_at`。
2. `class EventStore`：
   - `append(self, event: DomainEvent) -> None`：同 event_id 幂等；同 aggregate_id 的 version 必须严格递增，否则抛 `ConcurrencyError`。
   - `load(self, aggregate_id: str, after_version: int = 0) -> tuple[DomainEvent, ...]`。
3. `class PlanAggregate`：状态字段 `status`、`completed_tasks: set[str]`、`revision_count`；
   - `apply(self, event: DomainEvent) -> None`：处理 TASK_STARTED/TASK_COMPLETED/TASK_FAILED/REVISION_REQUESTED，未知事件抛 ValueError。
   - `@classmethod rehydrate(cls, events: Iterable[DomainEvent]) -> PlanAggregate`：按 version 顺序重放，发现断号抛 ConcurrencyError。
   - `start_task(task_id) -> DomainEvent`、`complete_task(task_id) -> DomainEvent`：只生成事件，不直接改状态。
4. `to_audit_record(event: DomainEvent) -> dict[str, object]`：输出脱敏审计记录，不含 token/完整用户输入。

【必须掌握】事件溯源、聚合、幂等、版本乐观锁、dataclass、set、纯函数式 apply、异常设计、审计脱敏。

【验收】追加/加载；重复 event_id；版本冲突；重放；断号/未知事件；任务重复完成；审计字段和敏感信息处理；并发 append。至少 12 个测试。

【建议目录】`events.py` 放 `DomainEvent/ConcurrencyError`；`store.py` 放带 `threading.Lock` 的 `EventStore`；
`aggregate.py` 放 `PlanAggregate`；`audit.py` 放脱敏函数；`solution.py` 统一导出。关键语法：
`@dataclass(frozen=True)` 防止事件被修改；`with self._lock:` 让“检查版本+写入”成为一个临界区；
`for event in events: aggregate.apply(event)` 是事件重放主链路。
"""

__all__: list[str] = []

# 进阶验收：增加 snapshot、事件 schema 版本、并发 append 压测和审计字段哈希化；仍保持事件不可变。
