"""
LangGraph 旅行规划工作流 - 主图定义
包含分支逻辑，根据需求动态选择执行哪些子图
"""
from typing import Literal

from langgraph.graph import StateGraph, START, END

from states import TravelPlanningState
from nodes import parse_user_request, analyze_requirements, merge_results
from subgraphs import (
    run_transportation_subgraph,
    run_accommodation_subgraph,
    run_attraction_subgraph,
    search_transportation_phase1,
    search_accommodation_phase1,
    search_attractions_phase1,
    select_transportation_phase2,
    select_accommodation_phase2,
    select_attractions_phase2,
)
from nodes import allocate_budget


# ==================== 条件路由函数 ====================

def route_after_analysis(state: TravelPlanningState) -> list[str]:
    """
    分析后路由函数 - 决定执行哪些子图
    使用 LangGraph 1.0+ 的路由模式，返回要执行的节点列表
    """
    routes = []

    if state.get("needs_transportation", True):
        routes.append("transportation_planning")

    if state.get("needs_accommodation", True):
        routes.append("accommodation_planning")

    if state.get("needs_attractions", True):
        routes.append("attraction_planning")

    # 如果没有任何规划需求，直接结束
    if not routes:
        routes.append("merge_results")

    return routes


# ==================== 主图构建 ====================

def create_travel_planning_graph() -> StateGraph:
    """创建旅行规划主图"""

    # 创建状态图
    graph = StateGraph(TravelPlanningState)

    # 添加节点
    graph.add_node("parse_user_request", parse_user_request)
    graph.add_node("analyze_requirements", analyze_requirements)
    graph.add_node("transportation_planning", run_transportation_subgraph)
    graph.add_node("accommodation_planning", run_accommodation_subgraph)
    graph.add_node("attraction_planning", run_attraction_subgraph)
    graph.add_node("merge_results", merge_results)

    # 定义边 - 线性流程
    graph.add_edge(START, "parse_user_request")
    graph.add_edge("parse_user_request", "analyze_requirements")

    # 条件分支 - 从分析节点到各个规划子图
    graph.add_conditional_edges(
        "analyze_requirements",
        route_after_analysis,
        {
            "transportation_planning": "transportation_planning",
            "accommodation_planning": "accommodation_planning",
            "attraction_planning": "attraction_planning",
            "merge_results": "merge_results",
        }
    )

    # 所有子图完成后汇聚到 merge_results
    graph.add_edge("transportation_planning", "merge_results")
    graph.add_edge("accommodation_planning", "merge_results")
    graph.add_edge("attraction_planning", "merge_results")

    # 最终结束
    graph.add_edge("merge_results", END)

    return graph


def create_travel_planning_graph_with_parallel() -> StateGraph:
    """
    创建旅行规划主图（使用并行分支模式）
    LangGraph 1.0+ 支持通过 send 实现动态并行分支
    """
    from langgraph.constants import Send

    def dynamic_route(state: TravelPlanningState) -> list[Send]:
        """动态路由 - 返回要并行执行的 Send 对象列表"""
        sends = []

        if state.get("needs_transportation", True):
            sends.append(Send("transportation_planning", state))

        if state.get("needs_accommodation", True):
            sends.append(Send("accommodation_planning", state))

        if state.get("needs_attractions", True):
            sends.append(Send("attraction_planning", state))

        return sends

    # 创建状态图
    graph = StateGraph(TravelPlanningState)

    # 添加节点
    graph.add_node("parse_user_request", parse_user_request)
    graph.add_node("analyze_requirements", analyze_requirements)
    graph.add_node("transportation_planning", run_transportation_subgraph)
    graph.add_node("accommodation_planning", run_accommodation_subgraph)
    graph.add_node("attraction_planning", run_attraction_subgraph)
    graph.add_node("merge_results", merge_results)

    # 定义边
    graph.add_edge(START, "parse_user_request")
    graph.add_edge("parse_user_request", "analyze_requirements")

    # 使用动态路由实现并行分支
    graph.add_conditional_edges("analyze_requirements", dynamic_route)

    # 所有子图汇聚
    graph.add_edge("transportation_planning", "merge_results")
    graph.add_edge("accommodation_planning", "merge_results")
    graph.add_edge("attraction_planning", "merge_results")
    graph.add_edge("merge_results", END)

    return graph


# ==================== 编译函数 ====================

def get_compiled_graph():
    """获取编译后的旅行规划图（并行版本）"""
    return create_travel_planning_graph_with_parallel().compile()


def get_compiled_graph_sequential():
    """获取编译后的旅行规划图（顺序版本）"""
    return create_travel_planning_graph().compile()


# ==================== 两阶段工作流 ====================

def create_two_phase_graph() -> StateGraph:
    """创建两阶段旅行规划图

    Phase 1（并行搜索）：
        parse_user_request → analyze_requirements → allocate_budget
                                              ↙        ↓         ↘
                                    search_transport  search_accommodation  search_attractions

    Phase 2（串行选择，有依赖）：
        select_transportation → select_accommodation → select_attractions → merge_results → END

    优势：
    - 搜索阶段保持并行（I/O 密集型：网络搜索 + LLM 调用）
    - 选择阶段串行化，后续选择可以引用前面的结果
    - 动态预算分配根据行程天数调整比例
    """
    graph = StateGraph(TravelPlanningState)

    # Phase 1 节点
    graph.add_node("parse_user_request", parse_user_request)
    graph.add_node("analyze_requirements", analyze_requirements)
    graph.add_node("allocate_budget", allocate_budget)
    graph.add_node("search_transportation", search_transportation_phase1)
    graph.add_node("search_accommodation", search_accommodation_phase1)
    graph.add_node("search_attractions", search_attractions_phase1)

    # Phase 2 节点
    graph.add_node("select_transportation", select_transportation_phase2)
    graph.add_node("select_accommodation", select_accommodation_phase2)
    graph.add_node("select_attractions", select_attractions_phase2)
    graph.add_node("merge_results", merge_results)

    # Phase 1: 解析 → 分析 → 预算分配
    graph.add_edge(START, "parse_user_request")
    graph.add_edge("parse_user_request", "analyze_requirements")
    graph.add_edge("analyze_requirements", "allocate_budget")

    # Phase 1: 预算分配后并行搜索
    graph.add_edge("allocate_budget", "search_transportation")
    graph.add_edge("allocate_budget", "search_accommodation")
    graph.add_edge("allocate_budget", "search_attractions")

    # Phase 2: 串行选择（有依赖关系）
    # 交通选择无依赖，可以最先选
    graph.add_edge("search_transportation", "select_transportation")

    # 住宿选择依赖交通（到达时间影响 check-in）
    graph.add_edge("search_accommodation", "select_accommodation")
    graph.add_edge("select_transportation", "select_accommodation")

    # 景点选择依赖住宿（酒店位置影响路线）
    graph.add_edge("search_attractions", "select_attractions")
    graph.add_edge("select_accommodation", "select_attractions")

    # 汇聚到合并
    graph.add_edge("select_attractions", "merge_results")
    graph.add_edge("merge_results", END)

    return graph


def get_compiled_two_phase_graph():
    """获取编译后的两阶段旅行规划图"""
    return create_two_phase_graph().compile()


# ==================== 图可视化 ====================

def visualize_graph():
    """可视化工作流图"""
    try:
        from IPython.display import Image, display

        graph = get_compiled_graph()
        display(Image(graph.get_graph().draw_mermaid_png()))
    except ImportError:
        # 如果不在 Jupyter 环境中，输出 Mermaid 代码
        print("```mermaid")
        print(get_mermaid_diagram())
        print("```")


def get_mermaid_diagram() -> str:
    """生成 Mermaid 图表代码"""
    return """
graph TB
    START([开始])
    parse_user_request[解析用户请求]
    analyze_requirements[分析规划需求]
    
    subgraph transportation_branch[交通规划分支]
        search_transportation[搜索交通方案]
        select_transportation[选择交通方案]
    end
    
    subgraph accommodation_branch[住宿规划分支]
        search_accommodation[搜索住宿方案]
        select_accommodation[选择住宿方案]
    end
    
    subgraph attraction_branch[景点规划分支]
        search_attractions[搜索景点]
        create_itinerary[创建行程]
    end
    
    merge_results[合并规划结果]
    END([结束])
    
    START --> parse_user_request
    parse_user_request --> analyze_requirements
    
    analyze_requirements -->|需要交通| search_transportation
    analyze_requirements -->|需要住宿| search_accommodation
    analyze_requirements -->|需要景点| search_attractions
    
    search_transportation --> select_transportation
    select_transportation --> merge_results
    
    search_accommodation --> select_accommodation
    select_accommodation --> merge_results
    
    search_attractions --> create_itinerary
    create_itinerary --> merge_results
    
    merge_results --> END
"""
