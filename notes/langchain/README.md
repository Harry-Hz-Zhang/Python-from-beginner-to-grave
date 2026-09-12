# LangChain 学习笔记与实验专区

本目录是专门用于学习、实验和记录 **LangChain 核心机制与 Agent 架构** 的实战专区，配合交互式 Jupyter Notebook 进行随学随练。

---

## 🛠️ 环境与 Notebook 使用指南

本项目已为你配置好完整的 LangChain 和 Jupyter Notebook 环境，并注册了项目专用内核：`Python 3.12 (python-agent-learning-notes)`。

### 方式一：在 PyCharm 中使用（推荐）
1. 在 PyCharm 中直接打开本目录下的任何 `.ipynb` 文件（例如 `01_langchain_quickstart.ipynb`）。
2. 在右上角的内核（Kernel）选择下拉菜单中，选择：
   👉 **`Python 3.12 (python-agent-learning-notes)`** 或当前项目的 `.venv` 解释器。
3. 点击单元格左侧的运行按钮即可直接交互执行。

### 方式二：在浏览器中启动 Jupyter Notebook
在项目根目录下打开终端（Ghostty），运行：

```bash
export LANG=en_US.UTF-8
export LC_ALL=en_US.UTF-8

# 启动 Jupyter Notebook 界面
uv run jupyter notebook notes/langchain/
```

或使用全功能的 JupyterLab：

```bash
uv run jupyter lab notes/langchain/
```

---

## 📚 建议学习进阶路线

1. **第 1 阶段：LCEL 与核心组件 (01-03)**
   - `01_langchain_quickstart.ipynb`：Prompt 模板、LCEL 管道与输出解析器（开箱即用）。
   - `02_models_and_chat_formats.ipynb`：ChatMessage（System/Human/AI/Tool）与多模型适配。
   - `03_runnable_primitives.ipynb`：RunnablePassthrough、RunnableParallel、RunnableLambda 与分支路由。

2. **第 2 阶段：工具调用与结构化输出 (04-06)**
   - `04_tool_calling_and_pydantic.ipynb`：`@tool` 装饰器、Pydantic 契约校验与 `with_structured_output`。
   - `05_memory_and_chat_history.ipynb`：短期会话记忆、窗口裁剪与消息摘要。

3. **第 3 阶段：Agent 架构与结合实战**
   - 与本项目 `exercises/` 题库结合联动（如 `exercise_21`、`exercise_22`、`exercise_23`、`exercise_51`）。

---

## 🔑 大模型 API Key 配置参考

在 Notebook 或实战中调用真实模型时，推荐在项目根目录创建 `.env` 文件（已在 `.gitignore` 中）：

```bash
OPENAI_API_KEY="sk-..."
OPENAI_BASE_URL="https://api.openai.com/v1" # 或兼容的国内服务地址，如 DeepSeek、通义千问等
```

在 Notebook 中直接加载：
```python
import os
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4o-mini", # 或 deepseek-chat
    temperature=0.7,
)
```
