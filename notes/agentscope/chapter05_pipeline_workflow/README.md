# 第五章：工作流编排与流水线语法糖 (Pipeline & Workflows)

## 1. 章节导读

在构建实际工程应用时，单一的智能体往往无法独立解决长链路问题，需要多个专长不同的智能体协同工作。

AgentScope 提供了清晰、声明式的高阶编排组件 —— **`Pipeline`**：
- **`SequentialPipeline`**：串行流水线。上一环节的输出自动作为下一环节的输入，实现链式任务推演。
- **`FanoutPipeline`**：并行分发管道。同一份输入被并发广播至多个独立 Agent（基于 `asyncio.gather` 并行加速），适用于多专家评审、多角度综合研判。
- **原生控制流 (Native Pythonic Control Flow)**：对于复杂的条件分支（`if/else`）和自我纠错循环（`while/for`），AgentScope 极力推崇开发者直接利用原生 Python 语法，无需被专有图语法绑定。

---

## 2. 流水线拓扑结构对比

```mermaid
graph TD
    subgraph Sequential ["串行流水线 (SequentialPipeline)"]
        S_In["初始输入 Msg"] --> S_A["需求分析 Agent"]
        S_A --> S_B["代码生成 Agent"]
        S_B --> S_C["测试用例 Agent"]
        S_C --> S_Out["交付产物 Msg"]
    end

    subgraph Fanout ["并行分发管道 (FanoutPipeline)"]
        F_In["待审方案 Msg"] --> F_Fork{"并发广播 (Gather)"}
        F_Fork --> F_Sec["安全专家 Agent"]
        F_Fork --> F_Perf["性能专家 Agent"]
        F_Fork --> F_Arch["架构专家 Agent"]
        F_Sec & F_Perf & F_Arch --> F_Agg["综合汇总 (Aggregator)"]
    end
```

---

## 3. 本章代码清单

| 脚本文件 | 演示重点 |
| :--- | :--- |
| [`01_sequential_pipeline.py`](01_sequential_pipeline.py) | 演示使用 `SequentialPipeline` 构建四阶段端到端软件交付链（需求 -> 架构 -> 编码 -> 测试） |
| [`02_fanout_pipeline.py`](02_fanout_pipeline.py) | 演示 `FanoutPipeline` 并行分发技术方案至三大领域专家（安全/性能/架构）并自动汇总评估 |
| [`03_conditional_loop_workflow.py`](03_conditional_loop_workflow.py) | 演示基于原生 Python 控制流实现代码生成、自动运行校验与最多 3 轮自我修复闭环回路 |
