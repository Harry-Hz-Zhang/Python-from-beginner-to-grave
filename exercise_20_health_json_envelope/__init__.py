"""题目 20：把 dataclass 转成 JSON。

服务之间需要传递结构化数据。本题只练 ``dataclasses.asdict`` 和 ``json.dumps``，不生成 proto，
不启动 gRPC server，也不处理 metadata 或 deadline。

【必须定义】
``@dataclass(frozen=True) class Health``：字段 ``status: str``；
``to_json(value: Health) -> str``：返回 UTF-8 JSON 字符串，保持字段名 ``status``，并允许中文内容。
``from_json(raw: str) -> Health``：从 JSON 恢复对象，缺少字符串 status 时抛 ``ValueError``。

【必须掌握】``dataclass``、``asdict``、``json.dumps(ensure_ascii=False)`` 和字符串结果。

【进阶扩展】模拟 gRPC/HTTP 通用 envelope（仍不启动服务）：
3. ``Health`` 增加可选 ``details: dict[str, object]``，序列化时深复制，避免调用方修改内部数据。
4. ``to_json`` 严格输出对象；``from_json`` 拒绝未知字段、非字符串 status 和非对象 details。
5. ``encode_health_batch(values)`` / ``decode_health_batch(raw)``：批量 JSON 数组保持顺序，单项错误报告索引。

【必须掌握】``field(default_factory=dict)``、深复制、JSON schema 校验和异常链。

【验收】除基础场景外，增加 details 隔离、未知字段、批量顺序、索引错误、中文和不可变性。至少 14 个断言。
"""

__all__: list[str] = []

# ============================================================================
# gRPC / protobuf 入门：本题只模拟 envelope，不启动真实服务
# ============================================================================
# gRPC 通常先写 ``.proto``，再用 grpcio-tools 生成 ``*_pb2.py``（消息类）和
# ``*_pb2_grpc.py``（客户端 Stub/服务端基类）。answer 目录的生成 stub 会导入
# ``grpc`` 与 ``google.protobuf``；本题自己的 solution.py 不需要这些网络 API。
#
#     import grpc
#     channel = grpc.insecure_channel("localhost:50051")
#     stub = agent_pb2_grpc.AgentServiceStub(channel)
#     result = stub.HealthCheck(agent_pb2.HealthRequest(), timeout=2.0)
#     channel.close()
#
# - ``insecure_channel(target)`` 是明文通道；生产环境使用 ``secure_channel`` 和凭证。
# - 生成的消息对象可直接给字段赋值；Stub 方法返回 protobuf response。
# - ``grpc.server(ThreadPoolExecutor(...))`` 创建同步服务端，异步版本在 ``grpc.aio``。
# - RPC 调用的 ``timeout/deadline`` 防止无限等待；服务端 context 可设置状态码/metadata。
# 先掌握本题的 JSON、错误和深复制边界，再迁移到 proto，调试更简单。
