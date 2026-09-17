"""AgentScope 1.0 消息持久化、JSON Lines 存盘与断点恢复 Demo

知识点：
1. 工业级场景下使用 JSONL 进行多智能体对话流增量持久化
2. Msg.to_dict() 与 Msg.from_dict() 的无损还原
3. 历史会话的重放 (Replay) 与上下文记忆重建
"""

import json
from pathlib import Path

from agentscope.message import Msg


def demo_msg_serialization() -> None:
    print("=== 演示 3：消息序列化持久化与 JSONL 恢复 ===")

    # 1. 模拟一段包含多轮交互的历史对话
    original_history = [
        Msg(name="System", role="system", content="你是智能运维排障助手。"),
        Msg(name="OpsEngineer", role="user", content="生产环境数据库连接池耗尽，报错 Timeout。"),
        Msg(name="DiagnosticAgent", role="assistant", content="建议执行 SHOW PROCESSLIST 检查是否有慢查询锁表。",
            metadata={"rule_id": "DB_001", "confidence": 0.95}),
        Msg(name="OpsEngineer", role="user", content="发现有一个报表导出的慢 SQL 占用了大量连接。"),
        Msg(name="DiagnosticAgent", role="assistant", content="立即 KILL 对应查询线程，并开启临时慢查询熔断限制。"),
    ]

    save_path = Path(__file__).parent / "conversation_history.jsonl"

    # 2. 将消息持久化为 JSON Lines 格式
    print(f"\n>>> 开始持久化 {len(original_history)} 条消息到: {save_path.name}")
    with open(save_path, "w", encoding="utf-8") as f:
        for msg in original_history:
            # 每条消息独占一行，便于流式写入与追加
            line = json.dumps(msg.to_dict(), ensure_ascii=False)
            f.write(line + "\n")

    print(f">>> 持久化完成！文件大小: {save_path.stat().st_size} bytes")

    # 3. 从 JSON Lines 文件中读取并还原 Msg 对象
    print("\n>>> 开始从磁盘读取并反序列化恢复消息栈...")
    recovered_history: list[Msg] = []
    with open(save_path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                data_dict = json.loads(line)
                restored_msg = Msg.from_dict(data_dict)
                recovered_history.append(restored_msg)

    print(f">>> 成功恢复 {len(recovered_history)} 条 Msg 对象！")

    # 4. 验证内容与元数据无损
    for idx, (orig, reco) in enumerate(zip(original_history, recovered_history, strict=True)):
        assert orig.id == reco.id, f"ID 不匹配: {orig.id} vs {reco.id}"
        assert orig.name == reco.name, f"Name 不匹配: {orig.name} vs {reco.name}"
        assert orig.content == reco.content, "Content 不匹配"
        assert orig.metadata == reco.metadata, "Metadata 不匹配"
        print(f"  [验证通过 #{idx}] {reco.name} ({reco.role}): {reco.content[:20]}... metadata={reco.metadata}")

    # 清理临时演示文件
    if save_path.exists():
        save_path.unlink()
        print("\n>>> 临时持久化演示文件已清理完毕。")


if __name__ == "__main__":
    demo_msg_serialization()
