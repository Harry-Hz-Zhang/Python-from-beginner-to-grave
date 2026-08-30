"""题目 12：用 httpx 读取一个上游 JSON 响应。

Agent 服务需要调用上游 HTTP API。本题只练一次异步 GET 和状态码检查，不做重试、熔断、
超时策略或 API key。测试使用 ``httpx.MockTransport``，绝不访问公网。

【必须定义】
``async get_json(client: httpx.AsyncClient, url: str) -> dict[str, object]``：发送 GET 请求，
调用 ``response.raise_for_status()``，确认 JSON 结果是字典后返回；非字典结果抛 ``TypeError``。
``async get_status(client, url) -> int``：复用相同请求边界，只返回状态码。

【必须掌握】``httpx.AsyncClient``、``await client.get``、``raise_for_status``、JSON 解码和类型判断。

【进阶扩展】新增 ``async get_json_retry(client, url, *, retries=2, timeout=5.0)``：
   每次请求使用 timeout；仅对 ``httpx.TransportError`` 和 5xx 重试，4xx 立即失败；重试耗尽保留最后一个异常。
   ``get_json``、``get_status`` 复用同一个请求辅助函数，避免重复写状态码处理。

【必须掌握】``asyncio.wait_for`` 或 httpx timeout、指数退避、异常分类和资源释放。

【验收】除基础场景外，增加 5xx 重试、4xx 不重试、传输异常、超时、重试次数校验和请求次数断言。至少 12 个断言。
"""

__all__: list[str] = []

# ============================================================================
# httpx 入门（本题实际使用的第三方库）
# ============================================================================
# httpx 是 HTTP 客户端；异步题使用 ``AsyncClient``，必须用 async with 关闭连接池：
#
#     import httpx
#     async with httpx.AsyncClient(timeout=5.0) as client:
#         response = await client.get(url, params={"q": "hello"}, headers={"X-ID": "1"})
#         response.raise_for_status()
#         data = response.json()
#
# - ``AsyncClient(timeout=...)``：timeout 可是秒数或 ``httpx.Timeout``；还常配 headers、transport。
# - ``client.get/post(url, *, params, headers, json, timeout)``：发送请求；本题只需 GET。
# - Response 的 ``status_code``、``headers``、``text``、``content``、``json()`` 用于读结果。
# - ``raise_for_status()``：4xx/5xx 抛 ``HTTPStatusError``，不要只检查字符串状态码。
# - ``TransportError``：连接/网络失败；``TimeoutException`` 是超时类错误，可按题意重试。
# - ``MockTransport(handler)``：测试假传输；handler 接收 Request 并返回 Response，绝不访问公网。
