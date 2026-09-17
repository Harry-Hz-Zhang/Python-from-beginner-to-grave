"""AgentScope 1.0 SequentialPipeline 串行流水线 Demo

知识点：
1. SequentialPipeline 的构造与串行消息传递机制
2. 多阶段智能体链式协作（需求分析 -> 架构设计 -> 代码实现 -> 单元测试）
3. 异常捕获与管道执行状态观测
"""

import asyncio
from collections.abc import Sequence

from agentscope.agent import AgentBase
from agentscope.message import Msg
from agentscope.pipeline import SequentialPipeline


class PipelineStageAgent(AgentBase):
    """流水线通用阶段智能体"""

    def __init__(self, stage_name: str, task_role: str) -> None:
        super().__init__()
        self.name = stage_name
        self.task_role = task_role

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        prev_content = msg.get_text_content() if isinstance(msg, Msg) else ""
        print(f"\n⚙️  [{self.name}] 正在执行阶段任务: 【{self.task_role}】...")

        # 模拟各阶段在上一环节产物上的增量推进
        stage_output = (
            f"=== 阶段产物：{self.name} ===\n"
            f"基于上游输入推进：\n{prev_content}\n"
            f"【{self.name} 交付结果】：完成 {self.task_role}，进入下一环节。"
        )

        return Msg(
            name=self.name,
            role="assistant",
            content=stage_output,
            metadata={"stage": self.name}
        )


async def demo_sequential_pipeline() -> None:
    print("=== 演示 1：SequentialPipeline 串行研发交付链 ===")

    # 1. 实例化四个阶段的专职 Agent
    analyzer = PipelineStageAgent("01_RequirementAnalyzer", "梳理核心用例与非功能性指标")
    architect = PipelineStageAgent("02_SystemArchitect", "产出微服务拓扑与数据库 ER 设计")
    coder = PipelineStageAgent("03_BackendDeveloper", "编写核心业务逻辑与 API 路由代码")
    tester = PipelineStageAgent("04_QATester", "编写单元测试与集成测试覆盖率报告")

    # 2. 将它们组合装配进 SequentialPipeline
    pipeline = SequentialPipeline([analyzer, architect, coder, tester])

    # 3. 提供初始输入消息
    user_request = Msg(
        name="BusinessOwner",
        role="user",
        content="我们需要开发一个高并发的抢购秒杀计数服务。"
    )

    print(f">>> 启动流水线，初始业务诉求: '{user_request.content}'")

    # 4. 执行整条流水线 (上一 Agent 的输出自动流向下游)
    final_output = await pipeline(user_request)

    print("\n==================================================")
    print("🎉 全流程串行流水线执行完成！最终交付物如下：")
    print("==================================================")
    print(final_output.content)


if __name__ == "__main__":
    asyncio.run(demo_sequential_pipeline())
