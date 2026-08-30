"""参考答案的最小 smoke 测试。

这些测试不是替代每题练习要求的完整测试，而是保证拆包后的入口、关键边界和
依赖安装没有断裂；学习者仍应在题目目录补齐题面要求的测试数量。
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from exercise_35_cli_logging_signals_answer import parse_args
from exercise_36_jsonl_schema_migration_answer import (
    AgentEventV1,
    AgentEventV2,
    EventFormatError,
    parse_event,
    read_jsonl,
    serialize_event,
    write_jsonl,
)
from exercise_37_jwt_rbac_security_answer import (
    AuthError,
    Principal,
    decode_token,
    encode_token,
    require_roles,
)
from exercise_38_event_sourcing_audit_log_answer import DomainEvent, EventStore, PlanAggregate, to_audit_record
from exercise_40_fastapi_websocket_session_answer import SessionHub, create_app


def test_jsonl_v1_migrates_and_writes_atomically(tmp_path: Path) -> None:
    """V1 应迁移为 V2，中文保留，文件可再次读取。"""

    event = AgentEventV1("e1", "s1", "token", {"text": "你好"}, "now")
    assert parse_event(serialize_event(event)) == AgentEventV2("e1", "s1", "token", {"text": "你好"}, "now")
    path = tmp_path / "events.jsonl"
    write_jsonl(path, [event])
    assert next(iter(read_jsonl(path))).event_id == "e1"
    assert "你好" in path.read_text(encoding="utf-8")


def test_jsonl_bad_line_contains_line_number(tmp_path: Path) -> None:
    """坏 JSON 必须告诉调用者具体行号。"""

    path = tmp_path / "bad.jsonl"
    valid = serialize_event(AgentEventV1("e1", "s1", "token", {}, "now"))
    path.write_text(f"{valid}\nnot-json\n", encoding="utf-8")
    with pytest.raises(EventFormatError, match="line 2"):
        tuple(read_jsonl(path))


def test_jwt_round_trip_and_rbac() -> None:
    """HS256 往返后可执行角色判断，缺角色返回 FORBIDDEN。"""

    principal = Principal("u1", frozenset({"reader"}), 110)
    token = encode_token(principal, "s" * 32, 100)
    assert decode_token(token, "s" * 32, 100) == principal
    require_roles(principal, frozenset({"reader"}))
    with pytest.raises(AuthError, match="insufficient role"):
        require_roles(principal, frozenset({"admin"}))


def test_event_store_and_rehydrate() -> None:
    """事件追加、幂等和聚合重放保持连续版本。"""

    aggregate = PlanAggregate("p1")
    started = aggregate.start_task("T1")
    aggregate.apply(started)
    completed = aggregate.complete_task("T1")
    store = EventStore()
    store.append(started)
    store.append(started)
    store.append(completed)
    restored = PlanAggregate.rehydrate(store.load("p1"))
    assert restored.completed_tasks == {"T1"}
    assert to_audit_record(DomainEvent("x", "p1", "X", {"token": "secret"}, 1, "now"))["payload"] == {"token": "***"}


def test_cli_parser_keeps_contract() -> None:
    """CLI 参数应转换为 frozen Settings。"""

    settings = parse_args(["--session-id", "s1", "--limit", "3", "--json"])
    assert (settings.session_id, settings.limit, settings.json_output) == ("s1", 3, True)


def test_websocket_auth_ping_and_publish() -> None:
    """WebSocket 鉴权成功后能收到 ping/pong 和 HTTP 广播事件。"""

    hub = SessionHub()
    app = create_app(hub, "key")
    with TestClient(app) as client, client.websocket_connect("/ws/s1") as websocket:
        websocket.send_json({"type": "auth", "api_key": "key"})
        response = client.post("/sessions/s1/events", json={"event": "token", "data": {"text": "hi"}})
        assert response.json() == {"receivers": 1}
        assert websocket.receive_json() == {"event": "token", "data": {"text": "hi"}}
        websocket.send_json({"type": "ping"})
        assert websocket.receive_json() == {"type": "pong"}


def test_websocket_rejects_bad_auth() -> None:
    """错误 API key 必须以 1008 policy violation 关闭。"""

    app = create_app(SessionHub(), "key")
    with TestClient(app) as client, client.websocket_connect("/ws/s1") as websocket:
        websocket.send_json({"type": "auth", "api_key": "bad"})
        with pytest.raises(Exception):
            websocket.receive_json()
