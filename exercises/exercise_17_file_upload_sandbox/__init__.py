"""题目 17：计算上传内容的 SHA-256。

文件上传的第一步是确认内容摘要。本题只练二进制读取和 ``hashlib.sha256``，不做路径沙箱、
大小限制、临时文件或 FastAPI。

【必须定义】
``sha256_bytes(source: BinaryIO) -> str``：从 source 分块读取二进制内容，返回小写十六进制 SHA-256；
source 必须支持 ``read(size)``，不能调用无参数 ``read()`` 一次性读完。
``sha256_file(path: str) -> str``：以 ``rb`` 打开文件并复用 sha256_bytes。

建议使用 ``io.BytesIO`` 写测试。循环读取固定大小的 chunk，每次调用 ``digest.update(chunk)``，
读到空字节串后结束，最后调用 ``hexdigest``。

【必须掌握】``hashlib``、``read(size)``、``bytearray``/哈希对象和十六进制摘要。

【进阶扩展】把摘要函数变成上传边界：
3. ``sha256_bytes(source, *, chunk_size=8192, max_bytes=None)``：校验正 chunk_size；超过 max_bytes 时抛 ``ValueError``，
   且不能继续读取；``sha256_file`` 透传限制。
4. ``verify_sha256(source, expected, max_bytes=None) -> bool``：使用 ``hmac.compare_digest`` 比较，拒绝空摘要。

【必须掌握】分块累计字节数、资源上下文、恒定时间比较和 ``Path``/``BinaryIO`` 类型边界。

【验收】除基础场景外，增加自定义分块、大小上限、读取异常传播、错误摘要、大小写摘要和文件句柄关闭。至少 12 个断言。
"""

__all__: list[str] = []
