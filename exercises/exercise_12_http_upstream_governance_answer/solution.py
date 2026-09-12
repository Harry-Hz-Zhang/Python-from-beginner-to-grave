"""题目 12 参考答案：HTTP JSON、超时与 5xx 重试。"""

import asyncio
from typing import Any

import httpx


async def get_json(client: httpx.AsyncClient, url: str) -> dict[str, object]:
    """GET 一个 JSON 对象；HTTP 错误交给 httpx 处理。"""

    response = await client.get(url)
    response.raise_for_status()
    value: Any = response.json()
    if not isinstance(value, dict):
        raise TypeError("upstream JSON must be an object")
    return value


async def get_status(client: httpx.AsyncClient, url: str) -> int:
    """只读取状态码，复用同样的 HTTP 调用边界。"""

    response = await client.get(url)
    response.raise_for_status()
    return response.status_code


async def get_text(client: httpx.AsyncClient, url: str) -> str:
    """复用状态检查后返回文本响应。"""

    response = await client.get(url)
    response.raise_for_status()
    return response.text


async def get_json_retry(
    client: httpx.AsyncClient, url: str, *, retries: int = 2, timeout: float = 5.0
) -> dict[str, object]:
    """仅对传输异常和 5xx 重试，4xx 立即失败。"""

    if retries < 0 or timeout <= 0:
        raise ValueError("retries must be non-negative and timeout positive")
    for attempt in range(retries + 1):
        try:
            response = await client.get(url, timeout=timeout)
            if response.status_code >= 500 and attempt < retries:
                await asyncio.sleep(0)
                continue
            response.raise_for_status()
            value: Any = response.json()
            if not isinstance(value, dict):
                raise TypeError("upstream JSON must be an object")
            return value
        except httpx.TransportError:
            if attempt == retries:
                raise
            await asyncio.sleep(0)
    raise AssertionError("unreachable")


async def _demo() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": True}, request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        assert await get_json(client, "https://fake.test") == {"ok": True}
        assert await get_status(client, "https://fake.test") == 200
        assert await get_text(client, "https://fake.test")
        assert await get_json_retry(client, "https://fake.test", retries=1) == {"ok": True}


if __name__ == "__main__":
    import asyncio

    asyncio.run(_demo())
