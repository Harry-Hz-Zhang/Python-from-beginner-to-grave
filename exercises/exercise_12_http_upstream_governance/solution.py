from __future__ import annotations

import asyncio
from typing import Any

import httpx


async def get_json(client: httpx.AsyncClient, url: str) -> dict[str, object]:
    """发送异步 GET 请求并解析强类型 JSON 对象。
    
    【防卫性数据解析与状态治理】：
    1. raise_for_status()：
       自动校验 HTTP 响应码。若遇到 4xx（客户端入参错误）或 5xx（服务端内部故障），
       立即抛出标准 httpx.HTTPStatusError，避免带有错误状态的响应体被误当作正常业务数据处理。
    2. JSON 根结构安全断言：
       JSON 规范允许顶层为数组（如 `[1, 2]`）或原始标量（如 `"str"`, `123`）。
       微服务契约明确要求上游返回必须是 JSON Object（即 Python 的字典类型）。
       若返回值不满足 `isinstance(value, dict)`，严格抛出 TypeError 阻断脏数据污染下游。
    """
    response = await client.get(url)
    response.raise_for_status()
    value: Any = response.json()
    if not isinstance(value, dict):
        raise TypeError("upstream JSON must be an object")
    return value


async def get_status(client: httpx.AsyncClient, url: str) -> int:
    """复用相同的 HTTP 请求边界，仅提取并返回 HTTP 状态码。"""
    response = await client.get(url)
    response.raise_for_status()
    return response.status_code


async def get_text(client: httpx.AsyncClient, url: str) -> str:
    """校验状态码后，读取上游的原始纯文本响应。"""
    response = await client.get(url)
    response.raise_for_status()
    return response.text


async def get_json_retry(
    client: httpx.AsyncClient, url: str, *, retries: int = 2, timeout: float = 5.0
) -> dict[str, object]:
    """工业级上游服务调用重试器：实现细粒度的错误分类与弹性重试。
    
    【核心治理哲学与差异化重试策略】：
    1. 参数防御校验：
       - retries 必须 >= 0；
       - timeout 必须 > 0。
    2. 4xx 快速失败（Fail-Fast）：
       若收到 4xx（如 400 Bad Request, 401 Unauthorized, 404 Not Found），
       表明是调用方传参或鉴权错误，无脑重试不仅毫无意义，还会加剧系统雪崩。
       因此 4xx 状态码通过 `response.raise_for_status()` 立即抛出异常向外终止。
    3. 5xx 与网络故障弹性重试：
       - 当收到 5xx（如 502 Bad Gateway, 503 Service Unavailable, 504 Gateway Timeout）或捕获到
         `httpx.TransportError`（网络连通性抖动、DNS 解析临时失败、TCP 握手超时等）时，
         在尝试次数未耗尽前，通过 `await asyncio.sleep(0)` 让出当前协程时间片，然后再发起下一次重试；
       - 若在最后一次尝试依然失败，则保留并抛出最后一个真实异常，确保调用方能够看到最精确的失败归因。
    """
    if retries < 0 or timeout <= 0:
        raise ValueError("retries must be non-negative and timeout positive")

    for attempt in range(retries + 1):
        try:
            response = await client.get(url, timeout=timeout)
            # 5xx 服务端瞬时故障且尚未耗尽重试次数：让出时间片并进入下一轮重试
            if response.status_code >= 500 and attempt < retries:
                await asyncio.sleep(0)
                continue

            # 4xx 在此处会立即被 raise_for_status 抛出并直接退出循环
            response.raise_for_status()
            value: Any = response.json()
            if not isinstance(value, dict):
                raise TypeError("upstream JSON must be an object")
            return value
        except httpx.TransportError:
            # 网络层传输抖动：若为最后一次则抛出，否则等待重试
            if attempt == retries:
                raise
            await asyncio.sleep(0)

    raise AssertionError("unreachable")


if __name__ == "__main__":
    # 模块自测断言（使用 MockTransport 纯内存模拟网络交互，严禁依赖真实公网环境）
    async def run_upstream_tests() -> None:
        call_count = 0

        # 模拟具备偶发故障的上游服务端
        def mock_handler(request: httpx.Request) -> httpx.Response:
            nonlocal call_count
            call_count += 1
            path = request.url.path

            if path == "/ok":
                return httpx.Response(200, json={"message": "success"}, request=request)
            elif path == "/not_dict":
                return httpx.Response(200, json=["not", "an", "object"], request=request)
            elif path == "/client_err":
                return httpx.Response(400, json={"error": "bad request"}, request=request)
            elif path == "/flaky_500":
                # 前两次返回 503，第三次成功
                if call_count <= 2:
                    return httpx.Response(503, json={"error": "service unavailable"}, request=request)
                return httpx.Response(200, json={"recovered": True}, request=request)
            return httpx.Response(404, request=request)

        async with httpx.AsyncClient(transport=httpx.MockTransport(mock_handler)) as client:
            # 1. 基础正常请求
            json_res = await get_json(client, "http://mock.local/ok")
            assert json_res == {"message": "success"}

            # 2. 状态码与文本获取
            assert await get_status(client, "http://mock.local/ok") == 200
            assert "success" in await get_text(client, "http://mock.local/ok")

            # 3. 非字典 JSON 抛出 TypeError
            try:
                await get_json(client, "http://mock.local/not_dict")
                raise AssertionError("Should raise TypeError for non-dict JSON")
            except TypeError:
                pass

            # 4. 4xx 快速失败验证（不触发重试）
            call_count = 0
            try:
                await get_json_retry(client, "http://mock.local/client_err", retries=2)
                raise AssertionError("Should fail fast on 4xx")
            except httpx.HTTPStatusError as err:
                assert err.response.status_code == 400
            assert call_count == 1, "4xx 绝不应执行多次重试"

            # 5. 5xx 重试成功验证
            call_count = 0
            retry_res = await get_json_retry(client, "http://mock.local/flaky_500", retries=2)
            assert retry_res == {"recovered": True}
            assert call_count == 3, "应重试 2 次并在第 3 次调用成功"

            # 6. 非法参数校验
            try:
                await get_json_retry(client, "http://mock.local/ok", retries=-1)
                raise AssertionError("Should raise ValueError for negative retries")
            except ValueError:
                pass

        print("Exercise 12 verified successfully!")

    asyncio.run(run_upstream_tests())