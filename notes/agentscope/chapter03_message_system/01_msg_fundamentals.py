"""AgentScope 1.0 Msg 基础属性与核心操作 Demo

知识点：
1. Msg 对象的创建、必要参数与可选属性
2. get_text_content() 安全提取文本
3. metadata 元数据携带与业务跟踪
4. 字典转换 to_dict() 与属性不可变性心智
"""

from agentscope.message import Msg


def demo_msg_fundamentals() -> None:
    print("=== 演示 1：Msg 核心属性与方法使用 ===")

    # 1. 基础纯文本消息
    msg_user = Msg(
        name="Engineer_Alex",
        role="user",
        content="请帮我评审这段 Python 异步协程代码。",
        metadata={"priority": "high", "department": "AI-Infra"}
    )

    print(">>> 消息基础信息：")
    print(f"ID (自动生成短唯一标识): {msg_user.id}")
    print(f"发言者名称 (name): {msg_user.name}")
    print(f"角色定位 (role): {msg_user.role}")
    print(f"生成时间戳 (timestamp): {msg_user.timestamp}")
    print(f"文本内容提取: {msg_user.get_text_content()}")
    print(f"业务元数据 (metadata): {msg_user.metadata}")

    # 2. 系统消息与助手消息
    msg_system = Msg(
        name="SystemAdmin",
        role="system",
        content="你是一位资深代码质量专家，只输出客观技术意见。"
    )
    print(f"系统消息设定 ({msg_system.role}): {msg_system.content}")

    msg_assistant = Msg(
        name="CodeReviewer",
        role="assistant",
        content="代码结构清晰，建议在 TaskGroup 中补充超时控制与取消处理。",
        metadata={"model": "qwen-max", "tokens": 42}
    )

    # 3. 序列化为字典对象
    dict_repr = msg_assistant.to_dict()
    print("\n>>> 消息转换为标准 Python 字典结构：")
    print(dict_repr)

    print("\n>>> 总结：Msg 是 AgentScope 中所有智能体、工具、管道传递的唯一标准数据容器！")


if __name__ == "__main__":
    demo_msg_fundamentals()
