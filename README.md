# AI 旅行规划助手

基于 LangGraph 工作流的智能旅行规划系统，支持 CLI 命令行交互和 Streamlit Web 界面。

## 功能特点

- 智能交通规划：AI 分析并推荐最优高铁/航班方案
- 精选住宿推荐：根据预算和偏好推荐酒店
- 景点智能推荐：匹配用户兴趣爱好，自动安排每日行程
- 预算智能控制：合理规划各项支出
- 联网搜索：通过 Tavily API 获取真实数据
- 多 LLM 支持：DashScope（通义千问）、OpenAI、Azure OpenAI、DeepSeek
- 工作流可视化：Mermaid 图、PNG 图片、HTML 报告

## 技术架构

```
LangGraph 1.0+ 工作流编排
├── 主图（并行分支模式）
│   ├── 解析用户请求 → 分析规划需求
│   ├── 交通规划子图（搜索 → 选择）
│   ├── 住宿规划子图（搜索 → 选择）
│   ├── 景点规划子图（搜索 → 创建行程）
│   └── 合并规划结果
├── LLM 层：DashScope / OpenAI / Azure / DeepSeek
├── 搜索层：Tavily API 联网搜索
└── 交互层：CLI 命令行 / Streamlit Web
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，填写你的 LLM API 密钥（至少配置一种）：

```env
# DashScope（通义千问）
DASHSCOPE_API_KEY=your_key_here
DASHSCOPE_MODEL_NAME=qwen3.5-plus

# 或 OpenAI
OPENAI_API_KEY=your_key_here
OPENAI_MODEL_NAME=gpt-4o-mini

# （可选）Tavily 联网搜索
TAVILY_API_KEY=your_key_here

# （可选）LangSmith 追踪
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_key_here
```

### 3. 运行

**CLI 模式：**

```bash
python main.py
```

提供演示模式（自动执行）和交互模式（手动输入旅行信息）两种选择。

**Web 模式：**

```bash
streamlit run web_app.py
```

浏览器打开提示的 URL，使用分步向导填写旅行信息并选择方案。

## 运行模式对比

| 特性 | CLI 模式 | Web 模式 |
|------|---------|---------|
| 子图执行 | **并行**（交通/住宿/景点同时搜索） | **串行**（分步向导，按用户操作依次执行） |
| 交互方式 | 命令行输入 + 方案确认弹窗 | Streamlit 分步向导界面 |
| 交互冲突 | 并行模式下多个子图同时弹出确认可能竞争终端输入 | 无此问题 |
| 可视化 | 终端 ASCII 图 + 可选导出文件 | 内置 HTML 报告下载 |

> **提示**：CLI 并行模式下，三个子图会同时调用 LLM 和 Tavily API，执行速度更快但交互体验较差。Web 模式虽然串行，但分步体验更友好。如需体验并行工作流，建议使用 CLI 演示模式（自动执行无交互）。

## 项目结构

```
.
├── main.py          # CLI 入口
├── web_app.py       # Streamlit Web界面
├── graph.py         # LangGraph 主图定义（含并行分支）
├── subgraphs.py     # 三个子图（交通/住宿/景点）
├── nodes.py         # 所有工作流节点逻辑
├── states.py        # 状态类型定义
├── llm.py           # 多 LLM 提供商适配
├── search.py        # Tavily 联网搜索
├── interactive.py   # CLI 交互确认模块
├── visualize.py     # 可视化输出（Mermaid/PNG/HTML）
├── pyproject.toml   # 项目配置
├── requirements.txt # 依赖列表
└── .env.example     # 环境变量示例
```

## 配置选项

### 可视化输出

CLI 运行完成后可选择保存：
- Mermaid 图表文件（`.mmd`）
- PNG 图片（需安装 `graphviz pygraphviz`）
- HTML 报告（含工作流图和执行结果）

### LangSmith 追踪

在 `.env` 中设置 `LANGCHAIN_TRACING_V2=true` 即可启用，可在 LangSmith 平台查看工作流执行细节。

## 开发

```bash
# 安装开发依赖
pip install -e ".[dev,viz]"

# 代码格式化
black .
ruff check .
```
