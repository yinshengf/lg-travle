# 基于 LangGraph 的 AI 旅行规划助手：并行搜索 + 串行选择的实战之路

> **摘要**：本文介绍如何使用 LangGraph 1.0+ 构建一个端到端的 AI 旅行规划系统，重点分享"两阶段工作流"架构设计：并行搜索获取真实数据 → 串行选择生成智能方案。文章包含完整的项目结构、核心代码和运行测试。

---

## 一、为什么需要工作流编排？

旅行规划本质上是一个**多步骤决策问题**：

1. 解析用户自然语言请求
2. 搜索交通方案（高铁/航班）
3. 搜索住宿推荐
4. 搜索景点信息
5. 综合前三步结果做出选择
6. 合并生成最终行程

传统的做法是写一堆 `if-else` + 同步调用，代码越写越乱。而 **LangGraph** 提供了状态机模型，每个步骤是一个"节点"，节点之间通过"边"连接，天然适合这种场景。

更关键的是，LangGraph 1.0+ 支持**并行分支**——交通、住宿、景点的搜索可以同时进行，大幅提升执行效率。

## 二、架构设计

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                    交互层                                │
│         CLI 命令行  /  Streamlit Web 界面               │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│              LangGraph 1.0+ 工作流编排                   │
│                                                         │
│  Phase 1（并行搜索）                                     │
│  parse_request → analyze → allocate_budget              │
│                          ↙      ↓        ↘             │
│                   搜索交通    搜索住宿    搜索景点        │
│                                                         │
│  Phase 2（串行选择）                                     │
│  选择交通 → 选择住宿 → 选择景点 → 合并结果               │
│    ↑          ↑           ↑                             │
│    └──────────┴───────────┘                             │
│         依赖前一阶段搜索结果                              │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│                    服务层                                │
│     LLM（DashScope/OpenAI）  +  Tavily 联网搜索         │
└─────────────────────────────────────────────────────────┘
```

### 2.2 为什么分两阶段？

最初的架构是"搜索→选择"作为一个子图整体执行，三个子图并行运行。但实际使用中发现一个问题：**选择阶段存在隐式依赖**。

- 选择住宿时，应该参考交通到达时间（到达晚了 check-in 要调整）
- 选择景点时，应该参考住宿位置（酒店附近景点优先安排）

所以调整为**两阶段模式**：

| 阶段 | 执行方式 | 说明 |
|------|---------|------|
| Phase 1：搜索 | 并行 | 三个搜索互不依赖，I/O 密集型任务适合并行 |
| Phase 2：选择 | 串行 | 交通 → 住宿 → 景点，后续选择可引用前面结果 |

## 三、项目结构

重构后的模块化结构如下：

```
.
├── main.py                  # CLI 入口
├── web_app.py               # Streamlit Web 入口
├── pyproject.toml           # 项目配置
└── travel_planner/          # 核心代码包
    ├── __init__.py
    ├── config.py            # 默认配置
    ├── states.py            # 状态类型定义（TypedDict）
    ├── graphs/              # 工作流图定义
    │   ├── main.py          # 主图（并行/串行/两阶段）
    │   └── subgraphs.py     # 子图 + Phase1/Phase2 包装器
    ├── nodes/               # 节点业务逻辑
    │   ├── core.py          # 解析/分析/预算/合并
    │   ├── transportation.py # 交通搜索 + 选择
    │   ├── accommodation.py  # 住宿搜索 + 选择
    │   └── attractions.py    # 景点搜索 + 行程创建
    ├── services/            # 外部服务
    │   ├── llm.py           # 多 LLM 适配（DashScope/OpenAI/Azure）
    │   └── search.py        # Tavily 联网搜索 + LLM 数据提取
    └── utils/               # 工具
        ├── interactive.py   # CLI 交互确认
        └── visualize.py     # Mermaid/PNG/HTML 可视化
```

## 四、核心实现

### 4.1 状态定义

LangGraph 的核心是 `StateGraph`，我们需要定义好状态结构：

```python
class TravelPlanningState(TypedDict):
    # 用户输入
    user_request: str
    origin: str
    destination: str
    start_date: str
    end_date: str
    total_budget: float
    interests: List[str]

    # 搜索结果（Phase 1 输出）
    transportation_search_result: Optional[dict]
    accommodation_search_result: Optional[dict]
    attraction_search_result: Optional[dict]

    # 预算分配
    transport_budget: Optional[float]
    hotel_budget_per_night: Optional[float]
    attraction_budget: Optional[float]

    # 最终结果
    transportation_result: Optional[dict]
    accommodation_result: Optional[dict]
    attraction_result: Optional[dict]
    final_plan: Optional[dict]

    # 消息日志（自动追加）
    messages: Annotated[List[str], add]
```

关键点：`Annotated[List[str], add]` 表示每次节点返回时，messages 列表会**追加**而非覆盖。但 streaming 打印时需要注意去重。

### 4.2 两阶段工作流图

```python
def create_two_phase_graph() -> StateGraph:
    graph = StateGraph(TravelPlanningState)

    # === Phase 1 节点 ===
    graph.add_node("parse_user_request", parse_user_request)
    graph.add_node("analyze_requirements", analyze_requirements)
    graph.add_node("allocate_budget", allocate_budget)
    graph.add_node("search_transportation", search_transportation_phase1)
    graph.add_node("search_accommodation", search_accommodation_phase1)
    graph.add_node("search_attractions", search_attractions_phase1)

    # === Phase 2 节点 ===
    graph.add_node("select_transportation", select_transportation_phase2)
    graph.add_node("select_accommodation", select_accommodation_phase2)
    graph.add_node("select_attractions", select_attractions_phase2)
    graph.add_node("merge_results", merge_results)

    # === Phase 1 边：串行前置 → 并行搜索 ===
    graph.add_edge(START, "parse_user_request")
    graph.add_edge("parse_user_request", "analyze_requirements")
    graph.add_edge("analyze_requirements", "allocate_budget")

    # 预算分配后，三个搜索并行执行
    graph.add_edge("allocate_budget", "search_transportation")
    graph.add_edge("allocate_budget", "search_accommodation")
    graph.add_edge("allocate_budget", "search_attractions")

    # === Phase 2 边：串行选择（有依赖）===
    graph.add_edge("search_transportation", "select_transportation")

    graph.add_edge("search_accommodation", "select_accommodation")
    graph.add_edge("select_transportation", "select_accommodation")  # 依赖交通结果

    graph.add_edge("search_attractions", "select_attractions")
    graph.add_edge("select_accommodation", "select_attractions")    # 依赖住宿结果

    graph.add_edge("select_attractions", "merge_results")
    graph.add_edge("merge_results", END)

    return graph
```

LangGraph 自动根据边关系判断哪些节点可以并行。`search_transportation`、`search_accommodation`、`search_attractions` 之间没有相互依赖的边，所以会并行执行。

### 4.3 动态预算分配

根据行程天数自动调整预算比例，这个节点在 Phase 1 中执行：

```python
def allocate_budget(state: TravelPlanningState) -> Dict[str, Any]:
    total = state.get("total_budget")

    # 计算天数
    start = datetime.strptime(state["start_date"], "%Y-%m-%d")
    end = datetime.strptime(state["end_date"], "%Y-%m-%d")
    duration = max((end - start).days, 1)

    # 按天数调整比例
    if duration <= 2:        # 短途：交通占比高
        trans_pct, hotel_pct, attr_pct = 0.25, 0.25, 0.50
    elif duration <= 5:      # 中途
        trans_pct, hotel_pct, attr_pct = 0.20, 0.40, 0.40
    else:                    # 长途：住宿占比高
        trans_pct, hotel_pct, attr_pct = 0.15, 0.55, 0.30

    return {
        "transport_budget": total * trans_pct,
        "hotel_budget_per_night": (total * hotel_pct) / duration,
        "attraction_budget": total * attr_pct,
    }
```

### 4.4 LLM + Tavily 联网搜索

搜索节点先通过 Tavily API 获取真实网络数据，再用 LLM 提取结构化信息：

```python
def search_transportation(state: TransportationState) -> Dict[str, Any]:
    origin = state["origin"]
    destination = state["destination"]

    # 1. 通过 Tavily 联网搜索
    from travel_planner.services.search import get_searcher
    searcher = get_searcher()
    web_options = searcher.search_transportation(origin, destination, preferred)

    if web_options:
        return {"transportation_options": web_options}

    # 2. 联网失败时使用模拟数据（兜底）
    return {"transportation_options": mock_data}
```

Tavily 搜索返回的是网页文本，需要用 LLM 解析为结构化 JSON：

```python
def search_transportation(self, origin, destination, preferences):
    query = f"{origin}到{destination}高铁动车航班 具体车次时间价格"
    results = self.search(query, max_results=10)

    # 合并搜索结果内容
    all_content = "\n\n".join(r["content"] for r in results[:6])

    # 用 LLM 从文本中提取结构化数据
    prompt = f"根据以下搜索线索，生成具体交通方案：\n{all_content}"
    system_prompt = """返回格式：{"options":[{"name":"G1234","type":"高铁",...}]}"""

    extracted = call_llm(prompt, system_prompt)
    # 解析 JSON，添加缺失字段...
```

### 4.5 Streaming 消息打印去重

`Annotated[List[str], add]` 让消息自动追加，但 `stream_mode="values"` 返回的是完整状态（累积的 messages）。如果不处理，同一消息会被重复打印：

```python
# ❌ 错误写法：每次打印全部 messages
for event in graph.stream(initial_state, stream_mode="values"):
    for msg in event["messages"]:
        print(msg)

# ✅ 正确写法：只打印新增消息
printed_count = 0
for event in graph.stream(initial_state, stream_mode="values"):
    messages = event.get("messages", [])
    for msg in messages[printed_count:]:
        print(f"   {msg}")
    printed_count = len(messages)
```

## 五、运行测试

### 5.1 CLI 模式

```bash
python main.py

# 选择演示模式后输出：
📊 工作流执行过程:

[当前步骤] 解析用户请求: 从上海到镇江的旅行
🚀 使用 DashScope（阿里云灵积）模型
   ✅ 已通过 AI 解析用户请求
[当前步骤] 分析规划需求
   📋 需求分析完成:
      - 交通规划: 需要
      - 住宿规划: 需要
      - 景点规划: 需要
[当前步骤] 动态分配预算
   💰 预算分配完成（4天行程）:
      - 交通: ¥2000 (20%)
      - 住宿: ¥4000 (40%) = ¥1000/晚
      - 景点: ¥4000 (40%)
...
[交通子图] 选择最佳交通方案
   ✅ AI 自动选择: G7126
[当前步骤] 合并规划结果
   ✅ 旅行计划生成完成！

💰 预估总费用: ¥2205.00
```

### 5.2 Web 模式

```bash
streamlit run web_app.py
```

浏览器打开后，通过分步向导完成交通选择 → 住宿选择 → 景点推荐，最终生成带可视化图表的旅行规划。

## 六、踩坑记录

### 坑 1：Python 包重构后的 import 路径

将 9 个平铺 `.py` 文件重构为 `travel_planner` 包后，内部模块的相对 import 需要全部更新：

```python
# ❌ 旧写法
from llm import call_llm
from states import TravelPlanningState

# ✅ 新写法
from travel_planner.services.llm import call_llm
from travel_planner.states import TravelPlanningState
```

同时要注意避免 `__init__.py` 中用 `import *` 做 wildcard export，容易引发循环导入。

### 坑 2：datetime 导入缺失

`subgraphs.py` 在 Phase 2 的 `select_attractions_phase2` 中使用了 `datetime.strptime`，但模块顶部忘记导入，导致并行分支执行到此处时 `NameError`：

```python
# 修复：在文件顶部添加
from datetime import datetime
```

### 坑 3：Windows 编码问题

Windows 默认编码为 GBK，emoji 字符打印会触发 `UnicodeEncodeError`。需要在入口文件统一设置 UTF-8：

```python
import sys
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
```

## 七、总结

这个项目最大的收获是理解了 LangGraph 的**并行分支机制**和**状态累积特性**：

1. **并行靠边的独立性**：LangGraph 根据边关系自动推断哪些节点可以并行，不需要手动指定
2. **状态追加 vs 覆盖**：`Annotated[List[str], add]` 让消息自动追加，但 streaming 打印时需要处理去重
3. **两阶段架构**：搜索并行 + 选择串行，兼顾效率与数据依赖

下一步计划：
- 支持更多城市模拟数据
- Web 界面接入实时进度条
- 增加测试用例

---

**项目地址**：[GitHub 仓库](https://github.com/fangys/travel-planning-workflow)

**技术栈**：LangGraph 1.0+ / DashScope (通义千问) / Tavily / Streamlit / Python 3.10+
