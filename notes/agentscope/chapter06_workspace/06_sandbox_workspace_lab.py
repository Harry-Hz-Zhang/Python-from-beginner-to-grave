# -*- coding: utf-8 -*-
"""AgentScope 2.0 工作空间 (Workspace) 与沙箱隔离防护实战。

本脚本演示：
1. LocalWorkspace 的路径逃逸安全拦截机制（禁止越权访问工作区外部敏感文件）。
2. 工作区内沙箱化文件读写生命周期。
3. 模拟大体积工具输出触发 Offloader 卸载机制，防止大模型上下文溢出。
"""

from __future__ import annotations

import asyncio
import os
import shutil
import sys
from pathlib import Path

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


class SecureLocalSandbox:
    """基于 LocalWorkspace 原理构建的安全沙箱演示器。

    【输入数据格式 (Input Format)】:
    {
        "target_path": "../../.env",
        "operation": "read"
    }

    【数据演变步骤 (Security Transformation)】:
    Step 1: 绝对路径解析: resolved = (workspace_dir / target_path).resolve()
    Step 2: 边界比对: 验证 resolved 是否属于 workspace_dir 的子树
    Step 3: 越权判定: 若逃逸出沙箱边界，抛出 PermissionError 强行阻断

    【输出数据格式 (Output Format)】:
    拦截状态: {"status": "BLOCKED", "reason": "Path traversal escape detected"}
    或放行写入: {"status": "ALLOWED", "resolved_path": "/path/to/sandbox/file.txt"}
    """

    def __init__(self, sandbox_root: Path) -> None:
        self.sandbox_root = sandbox_root.resolve()
        os.makedirs(self.sandbox_root, exist_ok=True)

    def safe_resolve(self, relative_path: str) -> Path:
        target = (self.sandbox_root / relative_path).resolve()
        if not target.is_relative_to(self.sandbox_root):
            raise PermissionError(
                f"【安全沙箱拦截】检测到路径穿越攻击！目标路径 '{target}' 试图逃逸出沙箱根目录 '{self.sandbox_root}'"
            )
        return target

    def write_file(self, rel_path: str, content: str) -> str:
        safe_path = self.safe_resolve(rel_path)
        safe_path.parent.mkdir(parents=True, exist_ok=True)
        safe_path.write_text(content, encoding="utf-8")
        return f"文件成功写入安全沙箱: {safe_path.name} (大小: {len(content)} 字节)"

    def read_file(self, rel_path: str) -> str:
        safe_path = self.safe_resolve(rel_path)
        if not safe_path.exists():
            raise FileNotFoundError(f"沙箱内文件不存在: {rel_path}")
        return safe_path.read_text(encoding="utf-8")


class MockDataOffloader:
    """模拟 AgentScope 2.0 的 Offloader 机制：将超大体积工具返回卸载到磁盘。"""

    def __init__(self, offload_dir: Path, threshold_bytes: int = 1024) -> None:
        self.offload_dir = offload_dir
        self.threshold_bytes = threshold_bytes
        os.makedirs(self.offload_dir, exist_ok=True)

    def process_output(self, tool_name: str, raw_content: str) -> dict[str, str]:
        size = len(raw_content.encode("utf-8"))
        if size > self.threshold_bytes:
            filename = f"offload_{tool_name}_{size}b.dat"
            target_path = self.offload_dir / filename
            target_path.write_text(raw_content, encoding="utf-8")
            return {
                "type": "offloaded_reference",
                "summary": f"【数据体积超出限制】工具产生 {size} 字节数据，已自动转存至沙箱磁盘以节约 Token。",
                "storage_uri": f"workspace://offload/{filename}",
                "preview": raw_content[:80] + " ... [截断]",
            }
        return {
            "type": "inline_content",
            "content": raw_content,
        }


async def main() -> None:
    print("=" * 70)
    print("[SANDBOX] 工作空间 (Workspace) 与沙箱隔离防护机制实战")
    print("=" * 70)

    test_dir = Path("./temp_sandbox_workspace").resolve()
    if test_dir.exists():
        shutil.rmtree(test_dir)

    try:
        # 1. 初始化安全工作区
        sandbox = SecureLocalSandbox(test_dir)
        print(f"[1. 工作空间就绪] 隔离根目录: {test_dir}")

        # 2. 正常沙箱内写入
        print("\n[2. 测试正常文件写入]")
        res_write = sandbox.write_file("reports/q3_summary.txt", "2026年第三季度营收稳步增长。")
        print(f"  -> {res_write}")
        content = sandbox.read_file("reports/q3_summary.txt")
        print(f"  -> 读取验证: \"{content}\"")

        # 3. 恶意逃逸攻击测试
        print("\n[3. 测试恶意路径穿越越权读取 (Path Traversal Attack)]")
        malicious_paths = [
            "../../.env",
            "../../../Windows/System32/drivers/etc/hosts",
            "reports/../../../../etc/passwd",
        ]
        for bad_path in malicious_paths:
            try:
                print(f"  尝试读取高危路径: '{bad_path}'")
                sandbox.read_file(bad_path)
            except PermissionError as e:
                print(f"  [BLOCKED 防护成功]: {e}")

        # 4. 大体积数据 Offloader 演示
        print("\n[4. 测试大体积工具输出自动卸载 (Offloading)]")
        offloader = MockDataOffloader(offload_dir=test_dir / "offload", threshold_bytes=500)
        huge_data = "【用户行为特征记录】" + "A" * 2000
        offload_result = offloader.process_output(tool_name="user_tracker", raw_content=huge_data)
        print(f"  -> Offloader 处理类型: {offload_result['type']}")
        print(f"  -> 注入 Prompt 的摘要: {offload_result['summary']}")
        print(f"  -> 持久化指针 URI     : {offload_result['storage_uri']}")
        print(f"  -> 局部预览           : {offload_result['preview']}")

    finally:
        if test_dir.exists():
            shutil.rmtree(test_dir)
        print("\n[清理完毕] 临时测试沙箱已被安全销毁。")
        print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
