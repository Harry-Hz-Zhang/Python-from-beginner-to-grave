"""AgentScope 1.0 基础初始化与环境配置 Demo

知识点：
1. agentscope.init() 在 1.0 版本中的核心参数解析
2. logging_path 运行日志文件的持久化配置
3. project, name 与 run_id 的工程元数据标识
4. studio_url 与 tracing_url（支持 Arize-Phoenix / Langfuse / OTel）
"""

import shutil
from pathlib import Path

import agentscope


def demo_init() -> None:
    print("=== 演示 1：AgentScope 1.0 全局初始化规范 ===")

    # 指定本地日志文件存储路径
    demo_log_dir = Path(__file__).parent / "demo_logs"
    if demo_log_dir.exists():
        shutil.rmtree(demo_log_dir)
    demo_log_dir.mkdir(parents=True, exist_ok=True)
    log_file = demo_log_dir / "agentscope_run.log"

    # 初始化 AgentScope 全局配置
    # 在 AgentScope 1.0 中，init 专职负责基础环境、日志及分布式追踪配置
    agentscope.init(
        project="AgentScope-Notes",           # 项目所属命名空间
        name="Chapter01-Init-Demo",            # 实例名称
        run_id="run_demo_001",                 # 运行 ID（用于分布式及 Studio 区分不同执行链路）
        logging_path=str(log_file),            # 运行日志保存路径
        logging_level="INFO",                  # 日志等级：DEBUG, INFO, WARNING, ERROR
        studio_url=None,                       # 可选：连接 AgentScope Studio Web 监控
        tracing_url=None,                      # 可选：连接第三方 OTel 平台（如 Phoenix / Langfuse）
    )

    print(">>> AgentScope 1.0 初始化完成！")
    print(f">>> 当前 AgentScope 版本: {agentscope.__version__}")
    print(f">>> 日志已开始记录到: {log_file.resolve()}")

    # 写入测试信息并检查日志
    agentscope.logger.info("这是一个通过 agentscope.logger 输出的测试信息，验证日志落地。")

    if log_file.exists():
        print(f">>> 成功验证日志文件已生成，大小: {log_file.stat().st_size} bytes")


if __name__ == "__main__":
    demo_init()
