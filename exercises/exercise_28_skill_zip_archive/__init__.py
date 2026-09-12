"""题目 28：列出 zip 包中的文件名。

发布 Skill 前至少要知道压缩包包含什么。本题只练标准库 ``zipfile``，不做路径校验、回滚或原子替换。

【必须定义】
``zip_names(path: str | Path) -> list[str]``：读取 zip 文件，按压缩包原顺序返回 ``namelist()``；
损坏或非 zip 文件让 ``zipfile.BadZipFile`` 原样抛出。
``contains(path: str | Path, name: str) -> bool``：判断压缩包是否包含指定文件名。

建议使用 ``zipfile.ZipFile`` 的 ``with`` 语句保证资源关闭；``namelist`` 已经按压缩包顺序返回名称。

测试可用 ``ZipFile.writestr`` 在临时路径生成压缩包；不要解压文件，也不要在本题提前处理路径穿越。

【必须掌握】``zipfile.ZipFile``、上下文管理器、``namelist`` 和异常传播。

【进阶扩展】新增发布校验：``validate_archive(path, required, max_files=100)`` 检查必需文件、重复成员和路径穿越；
``extract_safe(path, target)`` 仅允许解压到目标目录内，失败时不留下半成品文件。
【验收】增加必需文件、重复名、``../`` 成员、文件数量上限、安全解压和中文文件名。至少 12 个断言。
"""

__all__: list[str] = []
