"""题目 04：用 pathlib 读写 Agent 配置文件。

Agent 服务经常需要从文件读取一小段配置。本题只练 ``pathlib.Path`` 和文件读写，
不做目录沙箱、原子替换或自定义上下文管理器。

【必须定义】
1. ``read_text(path: str | Path) -> str``：使用 ``Path(path).read_text(encoding="utf-8")`` 读取文件，
   返回内容；文件不存在时让 ``FileNotFoundError`` 原样抛出。
2. ``write_text(path: str | Path, content: str) -> None``：以 UTF-8 写入文件，父目录已存在；
   覆盖旧内容并返回 None。

建议先在测试的临时目录写入一个文本文件，再把该路径传入函数；本题不要求你手动打开或关闭文件句柄。

【必须掌握】``Path``、``read_text``、UTF-8、标准异常传播。

【进阶扩展】把它改成一个可复用的工作区边界：
3. ``ensure_within(root, candidate) -> Path``：解析路径并拒绝 ``..`` 穿越或指向工作区外的路径。
4. ``atomic_write_text(path, content)``：使用同目录临时文件和 ``os.replace`` 原子覆盖，失败时不破坏旧文件。
5. ``read_lines(path, *, skip_empty=False) -> list[str]``：按 UTF-8 返回去掉换行的行，可选跳过空白行。

【必须掌握】``Path.resolve``、``relative_to``、``tempfile.NamedTemporaryFile``、``os.replace`` 和上下文管理器。

【验收】除基础场景外，增加路径穿越拒绝、原子写覆盖、写入失败保留旧内容、空行过滤、嵌套目录和中文路径。
至少 12 个断言。
"""

__all__: list[str] = []


# ============================================================================
# pathlib.Path 小白速查（本题最重要的知识）
# ============================================================================
#
# 先纠正一个容易混淆的说法：``pathlib`` 不是需要 pip 安装的外部库，
# 而是 Python 自带的标准库。只要安装 Python，就可以直接：
#
#     from pathlib import Path
#
# ``Path`` 表示一个“路径对象”。它只描述路径，不代表文件已经存在；
# ``Path("config.json")`` 创建成功，并不保证 config.json 已经创建。
# Path 是不可变对象，``path / "child.txt"`` 等操作会返回新的 Path，
# 不会修改原对象。路径分隔符由操作系统处理，macOS/Linux 使用 ``/``，
# Windows 会自动使用适合 Windows 的规则，所以不要手工拼接 ``"a/" + b``。

# ---------------------------------------------------------------------------
# 1. 创建 Path：构造参数、拼接和常用类方法
# ---------------------------------------------------------------------------
# Path(*pathsegments)
#   *pathsegments：一个或多个字符串、Path、或实现 ``os.PathLike`` 的对象。
#   无参数时得到当前目录 ``Path(".")``；传入绝对路径时，前面的相对片段会被覆盖。
#
#     root = Path("/tmp/agent")
#     config = root / "configs" / "app.json"   # 推荐的跨平台拼接
#     same = root.joinpath("configs", "app.json")
#     Path("~")                              # 只是字面量 ~，不会自动展开
#     Path.home() / "Desktop"                # 当前用户主目录
#     Path.cwd()                              # 当前工作目录（受 os.chdir 影响）
#
# ``/`` 运算符和 ``joinpath(*pathsegments)`` 等价；若后一个片段是绝对路径，
# 它会从新根开始，前面的片段被丢弃：``Path("/a") / "/b" == Path("/b")``。
# 用户输入拼接前应先校验，不要让绝对路径意外绕过工作区。

# ---------------------------------------------------------------------------
# 2. 路径组成属性：只读字符串/元组，不访问磁盘
# ---------------------------------------------------------------------------
# path.name       最后一个名称：Path("a/b.txt").name == "b.txt"。
# path.stem       去掉最后一个后缀："archive.tar.gz" 的 stem 是 "archive.tar"。
# path.suffix     最后一个后缀（含点）：".gz"；没有后缀时是空字符串。
# path.suffixes   所有后缀列表："archive.tar.gz" -> [".tar", ".gz"]。
# path.parent     直接父目录；根目录的 parent 仍是根目录。
# path.parents     可索引的所有祖先：parents[0] 是 parent，不能用负索引。
# path.parts      分段元组；绝对 POSIX 路径通常包含根 ``("/", "tmp", "x")``。
# path.anchor     根/盘符部分；path.drive 和 path.root 主要在 Windows 有区别。
# path.drive      Windows 盘符或 UNC 主机部分；macOS 通常为空字符串。
# path.root       根分隔符；相对路径通常为空字符串。
#
# 这些属性都是“纯计算”，不会因为文件不存在而报错。需要真正访问文件时，
# 使用下面的 ``exists/is_file/read_text`` 等方法。

# ---------------------------------------------------------------------------
# 3. 字符串转换和规范化：str、os.fspath、resolve
# ---------------------------------------------------------------------------
# str(path)        转成适合当前平台的普通字符串；日志、第三方 API 常用它。
# path.as_posix()  始终用 ``/`` 返回字符串，适合 URL/配置格式，不会访问磁盘。
# os.fspath(path)  取得底层文件系统字符串；open、sqlite3 等通常会自动支持 Path。
# path.as_uri()    转为 file:// URI；要求绝对路径，相对路径会 ValueError。
#
# path.expanduser()
#   把开头的 ``~`` 或 ``~user`` 展开为用户目录；找不到用户时抛 RuntimeError。
#   它不展开环境变量 ``$NAME``；环境变量请使用 os.environ/os.path.expandvars。
#
# path.absolute()
#   拼成绝对路径，但通常不消除 ``..`` 或符号链接；不用于安全边界判断。
#
# path.resolve(strict=False)
#   解析为绝对路径并消除 ``.``、``..``，同时尽可能解析符号链接。
#   strict=False（默认）允许目标不存在；strict=True 要求每一段都存在，
#   不存在时抛 FileNotFoundError。安全地判断工作区边界时优先 resolve。
#
#     candidate = (root / user_name).resolve()
#     try:
#         candidate.relative_to(root.resolve())
#     except ValueError:
#         raise ValueError("路径超出工作区")

# ---------------------------------------------------------------------------
# 4. 判断和元数据：exists、is_file、stat 等
# ---------------------------------------------------------------------------
# path.exists(*, follow_symlinks=True) -> bool
#   路径是否存在。损坏的链接、无权限或无法表示的路径可能返回 False；
#   它不等于“下一步打开一定成功”，避免 ``if exists(): open()`` 的竞态。
# path.is_file(*, follow_symlinks=True) -> bool
#   是否为普通文件；默认跟随符号链接。
# path.is_dir(*, follow_symlinks=True) -> bool
#   是否为目录。
# path.is_symlink() -> bool
#   本身是否为符号链接，不跟随到目标。
# path.is_absolute() -> bool
#   是否包含根/盘符；相对路径不访问磁盘。
# path.is_relative_to(other) -> bool
#   纯路径前缀判断，等价于“relative_to 不抛 ValueError”；不会自动 resolve，
#   所以面对 ``..`` 或符号链接的安全校验仍要先 resolve。
# path.relative_to(other, *, walk_up=False) -> Path
#   返回“从 other 走到 path”的相对路径；不在 other 下时抛 ValueError。
#   walk_up=True（Python 3.12+）允许通过 ``..`` 向上表达相对路径，但安全沙箱
#   判断通常保持默认 False，直接拒绝工作区外路径。
# path.match(path_pattern, *, case_sensitive=None) -> bool
#   判断路径是否匹配通配模式，如 ``Path("a/b.py").match("*.py")``；
#   ``*`` 不跨目录，``**`` 可表达多级目录。case_sensitive=None 使用平台默认。
# path.samefile(other) -> bool
#   比较两个现有路径是否指向同一个 inode；目标不存在或无权限会抛 OSError。
# path.stat(*, follow_symlinks=True) -> os.stat_result
#   读取大小、权限、mtime 等元数据；常见字段是 st_size、st_mtime。
# path.lstat() -> os.stat_result
#   类似 stat，但不跟随符号链接。
# path.owner()/path.group() -> str
#   返回文件所有者/组名；平台不支持、路径不存在或权限不足时可能抛 OSError/KeyError。
# path.chmod(mode, *, follow_symlinks=True) -> None
#   修改权限，如 ``0o600``；不要把用户输入直接当 mode。
#
# ``follow_symlinks`` 的含义：True 操作链接指向的目标，False 操作链接本身；
# 某些操作/平台不支持 False，可能抛 NotImplementedError。

# ---------------------------------------------------------------------------
# 5. 枚举目录：iterdir、glob、rglob、walk
# ---------------------------------------------------------------------------
# path.iterdir() -> Iterator[Path]
#   枚举直接子项；返回惰性迭代器，顺序不保证。路径不是目录时抛 NotADirectoryError。
#
# path.glob(pattern, *, case_sensitive=None, recurse_symlinks=False)
#   按通配模式查找后代路径：``*.json``、``**/*.py``；``**`` 可递归。
#   case_sensitive=None 使用平台默认，True/False 可强制大小写规则；
#   recurse_symlinks（新版本）决定递归时是否跟随目录符号链接。
# path.rglob(pattern, *, case_sensitive=None, recurse_symlinks=False)
#   递归版本，效果接近 ``glob("**/" + pattern)``。
#
#     for file in (root / "data").rglob("*.json"):
#         print(file)
#
# path.walk(top_down=True, on_error=None, follow_symlinks=False)
#   Python 3.12+ 的目录树遍历器，逐项产生 ``(dirpath, dirnames, filenames)``。
#   top_down=True 时可原地修改 dirnames 来剪枝；on_error 接收 OSError（None 表示忽略）；
#   follow_symlinks=False 防止目录链接造成循环，通常保持默认值。

# ---------------------------------------------------------------------------
# 6. 打开和读写文件：open、read_text、write_text、bytes
# ---------------------------------------------------------------------------
# path.open(mode="r", buffering=-1, encoding=None, errors=None, newline=None)
#   返回文件对象，推荐放进 with，离开代码块自动 flush/close。
#   mode："r" 读、"w" 覆盖写、"a" 追加、"x" 仅新建；加 "b" 二进制、"+" 读写。
#   buffering：-1 默认缓冲，0 仅二进制无缓冲，正整数指定缓冲区大小。
#   encoding：文本编码；跨机器的配置/日志明确写 ``"utf-8"``。
#   errors：解码/编码错误策略，如 ``"strict"``（默认）、``"ignore"``、``"replace"``。
#   newline：换行转换规则；None 使用通用换行，"" 保留原样。
#
# path.read_text(encoding=None, errors=None[, newline]) -> str
#   一次读完整个文本文件；本题统一用 ``encoding="utf-8"``。文件不存在抛
#   FileNotFoundError，权限不足抛 PermissionError，编码错误抛 UnicodeDecodeError。
#   ``newline`` 是较新 Python 版本才提供的可选参数；本项目 Python 3.12 代码只依赖前两个参数。
# path.write_text(data, encoding=None, errors=None, newline=None) -> int
#   用文本覆盖写入，返回写入的字符数；父目录不会自动创建，需先 mkdir。
# path.read_bytes() -> bytes / path.write_bytes(data: Buffer) -> int
#   不做编码转换，适合图片、压缩包、哈希输入；write_bytes 会覆盖旧文件。
#
#     path.parent.mkdir(parents=True, exist_ok=True)
#     with path.open("w", encoding="utf-8") as stream:
#         stream.write("你好\n")
#     text = path.read_text(encoding="utf-8")
#     lines = text.splitlines()       # 去掉各平台换行，保留空行

# ---------------------------------------------------------------------------
# 7. 创建、改名、替换和删除：会改变磁盘状态
# ---------------------------------------------------------------------------
# path.mkdir(mode=0o777, parents=False, exist_ok=False) -> None
#   创建目录。parents=True 连同缺失父目录创建；exist_ok=True 允许目录已存在。
#   mode 会受 umask 影响；同名普通文件仍会抛 FileExistsError。
# path.touch(mode=0o666, exist_ok=True) -> None
#   创建空文件或更新 mtime；exist_ok=False 可用于“必须新建”的场景。
# path.rename(target) -> Path
#   改名/移动，返回新路径；跨文件系统时可能失败，目标存在时平台行为不同。
# path.replace(target) -> Path
#   原子地用当前路径替换 target（目标存在会覆盖）；适合同一文件系统内的原子发布。
# path.unlink(missing_ok=False) -> None
#   删除文件或符号链接，不删除目录；missing_ok=True 时目标不存在不报错。
# path.rmdir() -> None
#   删除空目录；非空目录抛 OSError。不要用它递归删除未知目录。
#
#     tmp = path.with_name(f".{path.name}.tmp")
#     tmp.write_text(content, encoding="utf-8")
#     tmp.replace(path)                # 同目录时原子替换

# ---------------------------------------------------------------------------
# 8. 改写路径名称：with_name、with_stem、with_suffix
# ---------------------------------------------------------------------------
# path.with_name(name) -> Path
#   只替换最后的文件名；name 不能为空、不能包含路径分隔符。
# path.with_stem(stem) -> Path
#   只替换不含最后后缀的主体；没有 name（例如根目录）时抛 ValueError。
# path.with_suffix(suffix) -> Path
#   替换最后后缀；suffix 必须为空或以一个 ``.`` 开头，不能包含分隔符。
#
#     Path("report.txt").with_suffix(".json")  # report.json
#     Path("report.txt").with_stem("result")   # result.txt
#     Path("report.txt").with_name("final.txt")

# ---------------------------------------------------------------------------
# 9. 链接和底层文件系统操作（知道即可）
# ---------------------------------------------------------------------------
# path.symlink_to(target, target_is_directory=False) -> None
#   创建符号链接；target 可以是相对或绝对目标，Windows 可能需要权限。
# path.hardlink_to(target) -> None
#   创建硬链接；必须在同一文件系统，目录不能做硬链接。
# path.readlink() -> Path
#   读取符号链接保存的目标文本；本身不是链接时抛 OSError。
# path.is_fifo()/is_socket()/is_mount() -> bool
#   判断 FIFO、Unix socket、挂载点；属于平台相关的低频 API。
#
# ``link_to`` 等旧名称在新 Python 中可能已弃用；新代码优先使用
# ``hardlink_to``。除非明确需要链接，初学者先使用普通文件读写。

# ---------------------------------------------------------------------------
# 10. 本题四个实用模板
# ---------------------------------------------------------------------------
# A. UTF-8 读写：
#     def read_text(path: str | Path) -> str:
#         return Path(path).read_text(encoding="utf-8")
#
#     def write_text(path: str | Path, content: str) -> None:
#         Path(path).write_text(content, encoding="utf-8")
#
# B. 工作区边界：先把 root 和 candidate 都 resolve，再 relative_to；
#    relative_to 失败说明 candidate 在 root 外。不要只用字符串 startswith，
#    否则 /tmp/work2 会被误判为 /tmp/work 的子目录。
#
# C. 安全原子写：临时文件必须和目标位于同一目录/文件系统；写完 flush +
#    fsync 后再 ``os.replace(temp_name, target)``。replace 前失败，旧文件仍在。
#    这就是题目中 ``tempfile``、``os`` 和上下文管理器组合的原因。
#
# D. 读取行：``Path.read_text(...).splitlines()`` 会移除换行；
#    ``if line.strip()`` 可跳过空白行，但会保留非空行原本的内部空格。
