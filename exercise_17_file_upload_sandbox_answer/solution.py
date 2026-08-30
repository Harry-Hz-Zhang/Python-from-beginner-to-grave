"""题目 17 参考答案：分块摘要、大小上限与恒定时间校验。"""

from __future__ import annotations

import hashlib
import hmac
from pathlib import Path
from typing import BinaryIO


def sha256_bytes(source: BinaryIO, *, chunk_size: int = 8192, max_bytes: int | None = None) -> str:
    """分块读取并计算摘要，可选限制最大字节数。"""

    if chunk_size < 1 or (max_bytes is not None and max_bytes < 0):
        raise ValueError("invalid chunk_size or max_bytes")
    digest = hashlib.sha256()
    total = 0
    while chunk := source.read(chunk_size):
        total += len(chunk)
        if max_bytes is not None and total > max_bytes:
            raise ValueError("source exceeds max_bytes")
        digest.update(chunk)
    return digest.hexdigest()


def sha256_file(path: str | Path, *, chunk_size: int = 8192, max_bytes: int | None = None) -> str:
    """以二进制模式打开文件并复用分块摘要函数。"""

    with Path(path).open("rb") as source:
        return sha256_bytes(source, chunk_size=chunk_size, max_bytes=max_bytes)


def verify_sha256(source: BinaryIO, expected: str, *, max_bytes: int | None = None) -> bool:
    """使用恒定时间比较验证摘要。"""

    if not expected or len(expected) != 64:
        raise ValueError("expected digest must be 64 hex characters")
    actual = sha256_bytes(source, max_bytes=max_bytes)
    return hmac.compare_digest(actual, expected.lower())


def digest_metadata(source: BinaryIO, *, chunk_size: int = 8192, max_bytes: int | None = None) -> dict[str, object]:
    """同时返回摘要与读取字节数，便于上传审计。"""

    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    digest = hashlib.sha256()
    total = 0
    while chunk := source.read(chunk_size):
        total += len(chunk)
        if max_bytes is not None and total > max_bytes:
            raise ValueError("source exceeds max_bytes")
        digest.update(chunk)
    return {"sha256": digest.hexdigest(), "bytes": total}


if __name__ == "__main__":
    import io

    payload = b"a" * 9000
    expected = hashlib.sha256(payload).hexdigest()
    assert sha256_bytes(io.BytesIO(payload), chunk_size=101) == expected
    assert verify_sha256(io.BytesIO(payload), expected)
    try:
        sha256_bytes(io.BytesIO(payload), max_bytes=10)
    except ValueError:
        pass
    else:
        raise AssertionError("size limit should fail")
