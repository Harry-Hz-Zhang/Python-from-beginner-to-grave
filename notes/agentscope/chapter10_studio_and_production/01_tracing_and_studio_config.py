"""AgentScope 1.0 Studio 监控与 OpenTelemetry 链路追踪配置 Demo

知识点：
1. AgentScope 1.0 基于 OpenTelemetry 的统一链路追踪 (Tracing)
2. 通过 setup_tracing 与 studio_url 将运行链路推送到 Studio 或第三方平台
3. 追踪指标：智能体推理耗时、Token 用量统计与工具调用执行树
"""

from agentscope.tracing import setup_tracing


def demo_tracing_config() -> None:
    print("=== 演示 1：Studio 与 OpenTelemetry 链路追踪配置 ===")

    # 1. 模拟 Studio 本地服务地址
    studio_server_url = "http://localhost:3000"
    otel_endpoint = "http://localhost:4318/v1/traces"

    print(">>> 方案 A：在 agentscope.init() 中统一声明 Studio 与 Tracing 端点：")
    print(f"""
    agentscope.init(
        project="E-Commerce-Agent-Platform",
        name="OrderServiceCluster",
        run_id="run_prod_20260917_001",
        logging_level="INFO",
        studio_url="{studio_server_url}",      # 连接 AgentScope Studio 可视化看板
        tracing_url="{otel_endpoint}",        # 对接 Arize-Phoenix / Langfuse / Jaeger
    )
    """)

    # 2. 方案 B：使用底层的 setup_tracing 进行细粒度 OTel 配置
    print(">>> 方案 B：底层 setup_tracing 模块接入：")
    try:
        # 如果未拉起 OTel 收集器，避免抛出硬崩溃，仅做配置展示
        setup_tracing(endpoint=otel_endpoint)
        print(">>> 成功配置全局 OpenTelemetry Trace Exporter！")
    except Exception as e:
        print(f">>> [配置提示] 本地未检测到 OTel Collector 运行 ({e})，此项在生产环境开启即可。")

    print("\n>>> 总结：AgentScope 1.0 将全链路追踪标准化为 OTel 语义规范，")
    print(">>> 无论在 Studio 还是企业级 APM（SkyWalking/Datadog）中均能获得开箱即用的观测能力！")


if __name__ == "__main__":
    demo_tracing_config()
