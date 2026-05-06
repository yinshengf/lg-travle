"""
LangGraph 旅行规划工作流 - 子图定义
包含三个子图：交通规划、住宿规划、景点规划
"""
import sys
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from states import (
    TransportationState,
    AccommodationState,
    AttractionState,
)
from nodes import (
    search_transportation,
    select_transportation,
    search_accommodation,
    select_accommodation,
    search_attractions,
    create_itinerary,
)
from config import (
    DEFAULT_ORIGIN, DEFAULT_DESTINATION, DEFAULT_START_DATE, DEFAULT_END_DATE,
    DEFAULT_TOTAL_BUDGET, DEFAULT_INTERESTS, DEFAULT_PREFERRED_TRANSPORT, DEFAULT_ROOM_TYPE,
)


# ==================== 交通规划子图 ====================

def create_transportation_subgraph() -> StateGraph:
    """创建交通规划子图"""

    # 创建子图
    subgraph = StateGraph(TransportationState)

    # 添加节点
    subgraph.add_node("search_transportation", search_transportation)
    subgraph.add_node("select_transportation", select_transportation)

    # 定义边
    subgraph.add_edge(START, "search_transportation")
    subgraph.add_edge("search_transportation", "select_transportation")
    subgraph.add_edge("select_transportation", END)

    return subgraph


# ==================== 住宿规划子图 ====================

def create_accommodation_subgraph() -> StateGraph:
    """创建住宿规划子图"""

    # 创建子图
    subgraph = StateGraph(AccommodationState)

    # 添加节点
    subgraph.add_node("search_accommodation", search_accommodation)
    subgraph.add_node("select_accommodation", select_accommodation)

    # 定义边
    subgraph.add_edge(START, "search_accommodation")
    subgraph.add_edge("search_accommodation", "select_accommodation")
    subgraph.add_edge("select_accommodation", END)

    return subgraph


# ==================== 景点规划子图 ====================

def create_attraction_subgraph() -> StateGraph:
    """创建景点规划子图"""

    # 创建子图
    subgraph = StateGraph(AttractionState)

    # 添加节点
    subgraph.add_node("search_attractions", search_attractions)
    subgraph.add_node("create_itinerary", create_itinerary)

    # 定义边
    subgraph.add_edge(START, "search_attractions")
    subgraph.add_edge("search_attractions", "create_itinerary")
    subgraph.add_edge("create_itinerary", END)

    return subgraph


# ==================== 编译后的子图（懒加载缓存） ====================

_compiled_transportation = None
_compiled_accommodation = None
_compiled_attraction = None


def get_compiled_transportation_graph():
    """获取编译后的交通规划子图（带缓存）"""
    global _compiled_transportation
    if _compiled_transportation is None:
        _compiled_transportation = create_transportation_subgraph().compile()
    return _compiled_transportation


def get_compiled_accommodation_graph():
    """获取编译后的住宿规划子图（带缓存）"""
    global _compiled_accommodation
    if _compiled_accommodation is None:
        _compiled_accommodation = create_accommodation_subgraph().compile()
    return _compiled_accommodation


def get_compiled_attraction_graph():
    """获取编译后的景点规划子图（带缓存）"""
    global _compiled_attraction
    if _compiled_attraction is None:
        _compiled_attraction = create_attraction_subgraph().compile()
    return _compiled_attraction


# ==================== 子图节点包装器 ====================

def run_transportation_subgraph(state: dict) -> dict:
    """运行交通规划子图的包装函数"""
    from states import TravelPlanningState

    # 从主状态构建子图输入状态
    subgraph_input: TransportationState = {
        "origin": state.get("origin", DEFAULT_ORIGIN),
        "destination": state.get("destination", DEFAULT_DESTINATION),
        "budget": state.get("total_budget", DEFAULT_TOTAL_BUDGET) * 0.2,
        "preferred_transport": state.get("preferred_transport", DEFAULT_PREFERRED_TRANSPORT),
        "transportation_options": [],
        "selected_transportation": None,
        "messages": [],
        "interactive_mode": state.get("interactive_mode", False),
    }

    # 运行子图
    compiled_graph = get_compiled_transportation_graph()
    result = compiled_graph.invoke(subgraph_input)

    # 提取结果并返回主状态更新
    selected = result.get("selected_transportation")

    return {
        "transportation_result": {
            "type": selected.get("type") if selected else None,
            "name": selected.get("name") if selected else None,
            "departure_time": selected.get("departure_time") if selected else None,
            "arrival_time": selected.get("arrival_time") if selected else None,
            "duration": selected.get("duration") if selected else None,
            "cost": selected.get("cost") if selected else 0,
        },
        "messages": result.get("messages", []),
    }


def run_accommodation_subgraph(state: dict) -> dict:
    """运行住宿规划子图的包装函数"""

    # 从主状态构建子图输入状态
    subgraph_input: AccommodationState = {
        "location": state.get("destination", DEFAULT_DESTINATION),
        "check_in_date": state.get("start_date", DEFAULT_START_DATE),
        "check_out_date": state.get("end_date", DEFAULT_END_DATE),
        "budget_per_night": state.get("total_budget", DEFAULT_TOTAL_BUDGET) * 0.15,
        "room_type": state.get("room_type", DEFAULT_ROOM_TYPE),
        "accommodation_options": [],
        "selected_accommodation": None,
        "messages": [],
        "interactive_mode": state.get("interactive_mode", False),
    }

    # 运行子图
    compiled_graph = get_compiled_accommodation_graph()
    result = compiled_graph.invoke(subgraph_input)

    # 提取结果并返回主状态更新
    selected = result.get("selected_accommodation")

    return {
        "accommodation_result": {
            "name": selected.get("name") if selected else None,
            "type": selected.get("type") if selected else None,
            "room_type": selected.get("room_type") if selected else None,
            "price_per_night": selected.get("price_per_night") if selected else 0,
            "total_cost": selected.get("total_cost") if selected else 0,
            "nights": selected.get("nights") if selected else 0,
            "rating": selected.get("rating") if selected else 0,
            "location": selected.get("location") if selected else None,
        },
        "messages": result.get("messages", []),
    }


def run_attraction_subgraph(state: dict) -> dict:
    """运行景点规划子图的包装函数"""
    from datetime import datetime

    # 计算游玩天数
    try:
        start = datetime.strptime(
            state.get("start_date", DEFAULT_START_DATE), "%Y-%m-%d")
        end = datetime.strptime(
            state.get("end_date", DEFAULT_END_DATE), "%Y-%m-%d")
        duration = (end - start).days
    except ValueError:
        duration = 5

    # 从主状态构建子图输入状态
    subgraph_input: AttractionState = {
        "location": state.get("destination", DEFAULT_DESTINATION),
        "interests": state.get("interests", DEFAULT_INTERESTS),
        "visit_duration": duration,
        "must_visit": [],
        "attraction_recommendations": [],
        "itinerary": None,
        "messages": [],
        "interactive_mode": state.get("interactive_mode", False),
    }

    # 运行子图
    compiled_graph = get_compiled_attraction_graph()
    result = compiled_graph.invoke(subgraph_input)

    # 提取结果并返回主状态更新
    itinerary = result.get("itinerary")

    return {
        "attraction_result": {
            "itinerary": itinerary,
            "total_cost": itinerary.get("total_cost", 0) if itinerary else 0,
            "attraction_count": itinerary.get("attraction_count", 0) if itinerary else 0,
        },
        "messages": result.get("messages", []),
    }
