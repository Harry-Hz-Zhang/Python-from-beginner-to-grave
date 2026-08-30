"""题目 36：JSONL 事件的编解码与惰性读取。

主线只练 dataclass、JSON 行解析、行号错误和生成器读取。V1→V2 migration 与原子
replace 是第二阶段扩展；先保证一行一事件、坏行可定位、中文不乱码。

背景：执行历史以 JSONL 保存，版本升级后仍要读取旧记录。交付 `solution.py`、`test_solution.py`，只使用标准库。

【必须定义】
1. `@dataclass(frozen=True) class AgentEventV1`：`event_id`、`session_id`、`kind`、`payload`、`created_at`。
2. `@dataclass(frozen=True) class AgentEventV2`：在 V1 字段基础增加 `schema_version: int = 2` 和 `trace_id: str | None = None`。
3. `serialize_event(event: AgentEventV1 | AgentEventV2) -> str`：输出单行 JSON，中文不转义，字段排序稳定，版本字段必有。
4. `parse_event(line: str) -> AgentEventV2`：接受版本 1/2；V1 迁移时 trace_id=None；JSON/字段/版本错误抛 `EventFormatError`，错误包含行号由上层补充。
5. `read_jsonl(path: Path) -> Iterator[AgentEventV2]`：逐行读取，坏行抛 `EventFormatError("line N: ...")`；不全量加载。
6. 【扩展】`write_jsonl(path: Path, events: Iterable[AgentEventV1 | AgentEventV2]) -> None`：临时文件写入后原子 replace，UTF-8。

【必须掌握】dataclass、Union、json.dumps/loads、迭代器、异常链、Path、临时文件、原子写入、schema migration。
不要用 pickle 保存不可信输入。

【验收】V1/V2 往返；V1→V2 迁移；坏 JSON/未知版本/缺字段；行号；中文；大文件惰性读取；写入中断不破坏旧文件。至少 10 个测试。

【建议目录】`models.py` 放两个 dataclass 和 `EventFormatError`；`codec.py` 放 `serialize_event/parse_event`；
`storage.py` 放 `read_jsonl/write_jsonl`；`solution.py` 统一导出。关键语法：`yield parse_event(line)` 实现惰性迭代；
`raise EventFormatError(...) from error` 保留异常链；`os.replace(temp_name, path)` 在同一目录完成原子替换。
"""

__all__: list[str] = []

# 进阶验收：增加坏 UTF-8/重复 event_id/版本未知、惰性读取大文件，以及写入中断后的临时文件清理。
