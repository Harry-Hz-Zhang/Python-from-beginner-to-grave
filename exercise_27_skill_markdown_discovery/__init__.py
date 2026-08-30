"""题目 27：读取 Skill.md 的第一行标题。

Skill 文件首先是普通 Markdown。本题只练 Path 读取和简单字符串判断，不做 frontmatter、BFS 或插件隔离。

【必须定义】
``read_title(path: str | Path) -> str``：读取 UTF-8 文本，返回第一个以 ``# `` 开头的标题内容；
没有标题时抛 ``ValueError``；文件不存在时保留 ``FileNotFoundError``。
``list_titles(directory: str | Path) -> list[str]``：按文件名排序读取目录中所有 ``*.md``，跳过没有标题的文件。

建议逐行扫描并在找到第一个标题后立即 ``return``；不要为此题实现 Markdown 解析器或递归目录搜索。

测试文件可以用 ``tmp_path`` 创建最小 Markdown；把文件 I/O 限制在这个函数内，便于后续替换为真实 Skill 目录。

【必须掌握】``Path.read_text``、``splitlines``、``startswith`` 和 ``removeprefix``。

【进阶扩展】解析 Skill frontmatter：新增 ``SkillMeta``、``read_skill(path)``，读取 ``name/description/allowed-tools``；
拒绝重复字段和缺少 name，``list_skills`` 只返回合法 Skill 并按 name 排序。
【验收】增加 YAML-like frontmatter、工具列表、缺字段、重复字段、排序和非法 Markdown。至少 12 个断言。
"""

__all__: list[str] = []
