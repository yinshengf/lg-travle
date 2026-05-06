"""
LangGraph 旅行规划工作流 - 子图定义
包含三个子图：交通规划、住宿规划、景点规划
以及两阶段工作流的 Phase 1（搜索）和 Phase 2（选择）包装器
"""
from datetime import datetime
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from travel_planner.states import (
    TransportationState, AccommodationState, AttractionState,
)
from travel_planner.nodes.transportation import search_transportation, select_transportation
from travel_planner.nodes.accommodation import search_accommodation, select_accommodation
from travel_planner.nodes.attractions import search_attractions, create_itinerary
from travel_planner.config import (
    DEFAULT_ORIGIN, DEFAULT_DESTINATION, DEFAULT_START_DATE, DEFAULT_END_DATE,
    DEFAULT_TOTAL_BUDGET, DEFAULT_INTERESTS, DEFAULT_PREFERRED_TRANSPORT, DEFAULT_ROOM_TYPE,
)


# ==================== 子图创建 ====================

def create_transportation_subgraph() -> StateGraph:
    subgraph = StateGraph(TransportationState)
    subgraph.add_node("search_transportation", search_transportation)
    subgraph.add_node("select_transportation", select_transportation)
    subgraph.add_edge(START, "search_transportation")
    subgraph.add_edge("search_transportation", "select_transportation")
    subgraph.add_edge("select_transportation", END)
    return subgraph


def create_accommodation_subgraph() -> StateGraph:
    subgraph = StateGraph(AccommodationState)
    subgraph.add_node("search_accommodation", search_accommodation)
    subgraph.add_node("select_accommodation", select_accommodation)
    subgraph.add_edge(START, "search_accommodation")
    subgraph.add_edge("search_accommodation", "select_accommodation")
    subgraph.add_edge("select_accommodation", END)
    return subgraph


def create_attraction_subgraph() -> StateGraph:
    subgraph = StateGraph(AttractionState)
    subgraph.add_node("search_attractions", search_attractions)
    subgraph.add_node("create_itinerary", create_itinerary)
    subgraph.add_edge(START, "search_attractions")
    subgraph.add_edge("search_attractions", "create_itinerary")
    subgraph.add_edge("create_itinerary", END)
    return subgraph


# ==================== 编译后的子图（懒加载缓存） ====================

_compiled_transportation = None
_compiled_accommodation = None
_compiled_attraction = None


def get_compiled_transportation_graph():
    global _compiled_transportation
    if _compiled_transportation is None:
        _compiled_transportation = create_transportation_subgraph().compile()
    return _compiled_transportation


def get_compiled_accommodation_graph():
    global _compiled_accommodation
    if _compiled_accommodation is None:
        _compiled_accommodation = create_accommodation_subgraph().compile()
    return _compiled_accommodation


def get_compiled_attraction_graph():
    global _compiled_attraction
    if _compiled_attraction is None:
        _compiled_attraction = create_attraction_subgraph().compile()
    return _compiled_attraction


# ==================== 子图节点包装器 ====================

def run_transportation_subgraph(state: dict) -> dict:
    from travel_planner.states import TravelPlanningState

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

    compiled_graph = get_compiled_transportation_graph()
    result = compiled_graph.invoke(subgraph_input)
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

    compiled_graph = get_compiled_accommodation_graph()
    result = compiled_graph.invoke(subgraph_input)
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
    from datetime import datetime

    try:
        start = datetime.strptime(state.get("start_date", DEFAULT_START_DATE), "%Y-%m-%d")
        end = datetime.strptime(state.get("end_date", DEFAULT_END_DATE), "%Y-%m-%d")
        duration = (end - start).days
    except ValueError:
        duration = 5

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

    compiled_graph = get_compiled_attraction_graph()
    result = compiled_graph.invoke(subgraph_input)
    itinerary = result.get("itinerary")

    return {
        "attraction_result": {
            "itinerary": itinerary,
            "total_cost": itinerary.get("total_cost", 0) if itinerary else 0,
            "attraction_count": itinerary.get("attraction_count", 0) if itinerary else 0,
        },
        "messages": result.get("messages", []),
    }


# ==================== 两阶段工作流：Phase 1 并行搜索 ====================

def search_transportation_phase1(state: dict) -> dict:
    origin = state.get("origin", DEFAULT_ORIGIN)
    destination = state.get("destination", DEFAULT_DESTINATION)
    budget = state.get("transport_budget", state.get("total_budget", DEFAULT_TOTAL_BUDGET) * 0.2)
    preferred = state.get("preferred_transport", DEFAULT_PREFERRED_TRANSPORT)

    search_state = {
        "origin": origin, "destination": destination,
        "budget": budget, "preferred_transport": preferred,
        "transportation_options": [], "selected_transportation": None,
        "messages": [], "interactive_mode": False,
    }
    result = search_transportation(search_state)

    return {
        "transportation_search_result": {
            "origin": origin, "destination": destination,
            "options": result.get("transportation_options", []),
            "budget": budget, "preferred_transport": preferred,
        },
        "messages": result.get("messages", []),
    }


def search_accommodation_phase1(state: dict) -> dict:
    destination = state.get("destination", DEFAULT_DESTINATION)
    check_in = state.get("start_date", DEFAULT_START_DATE)
    check_out = state.get("end_date", DEFAULT_END_DATE)
    budget_per_night = state.get("hotel_budget_per_night", state.get("total_budget", DEFAULT_TOTAL_BUDGET) * 0.15)
    room_type = state.get("room_type", DEFAULT_ROOM_TYPE)

    search_state = {
        "location": destination, "check_in_date": check_in, "check_out_date": check_out,
        "budget_per_night": budget_per_night, "room_type": room_type,
        "accommodation_options": [], "selected_accommodation": None,
        "messages": [], "interactive_mode": False,
    }
    result = search_accommodation(search_state)

    return {
        "accommodation_search_result": {
            "location": destination, "check_in_date": check_in, "check_out_date": check_out,
            "options": result.get("accommodation_options", []),
            "budget_per_night": budget_per_night, "room_type": room_type,
        },
        "messages": result.get("messages", []),
    }


def search_attractions_phase1(state: dict) -> dict:
    from datetime import datetime

    destination = state.get("destination", DEFAULT_DESTINATION)
    interests = state.get("interests", DEFAULT_INTERESTS)
    budget = state.get("attraction_budget", state.get("total_budget", DEFAULT_TOTAL_BUDGET) * 0.4)

    try:
        start = datetime.strptime(state.get("start_date", DEFAULT_START_DATE), "%Y-%m-%d")
        end = datetime.strptime(state.get("end_date", DEFAULT_END_DATE), "%Y-%m-%d")
        duration = max((end - start).days, 1)
    except ValueError:
        duration = 3

    search_state = {
        "location": destination, "interests": interests, "visit_duration": duration,
        "must_visit": [], "attraction_recommendations": [],
        "itinerary": None, "messages": [], "interactive_mode": False,
    }
    result = search_attractions(search_state)

    return {
        "attraction_search_result": {
            "location": destination, "interests": interests,
            "options": result.get("attraction_recommendations", []),
            "budget": budget,
        },
        "messages": result.get("messages", []),
    }


# ==================== 两阶段工作流：Phase 2 串行选择 ====================

def select_transportation_phase2(state: dict) -> dict:
    search_result = state.get("transportation_search_result", {})
    if not search_result or not search_result.get("options"):
        return {"transportation_result": None, "messages": ["⚠️ 交通搜索无结果"]}

    select_state = {
        "origin": search_result.get("origin", DEFAULT_ORIGIN),
        "destination": search_result.get("destination", DEFAULT_DESTINATION),
        "budget": search_result.get("budget", 0),
        "preferred_transport": search_result.get("preferred_transport", DEFAULT_PREFERRED_TRANSPORT),
        "transportation_options": search_result["options"],
        "selected_transportation": None,
        "messages": [],
        "interactive_mode": state.get("interactive_mode", False),
    }
    result = select_transportation(select_state)
    selected = result.get("selected_transportation")

    if not selected:
        return {"transportation_result": None, "messages": ["⚠️ 交通方案选择失败"]}

    return {
        "transportation_result": {
            "type": selected.get("type"),
            "name": selected.get("name"),
            "departure_time": selected.get("departure_time"),
            "arrival_time": selected.get("arrival_time"),
            "duration": selected.get("duration"),
            "cost": selected.get("cost", 0),
            "ai_reason": selected.get("ai_reason"),
        },
        "messages": result.get("messages", []),
    }


def select_accommodation_phase2(state: dict) -> dict:
    search_result = state.get("accommodation_search_result", {})
    transport_result = state.get("transportation_result", {})

    if not search_result or not search_result.get("options"):
        return {"accommodation_result": None, "messages": ["⚠️ 住宿搜索无结果"]}

    check_in = search_result.get("check_in_date", DEFAULT_START_DATE)
    arrival_time = transport_result.get("arrival_time") if transport_result else None
    arrival_info = f" (到达时间: {arrival_time})" if arrival_time else ""

    try:
        start = datetime.strptime(search_result.get("check_in_date", DEFAULT_START_DATE), "%Y-%m-%d")
        end = datetime.strptime(search_result.get("check_out_date", DEFAULT_END_DATE), "%Y-%m-%d")
        nights = max((end - start).days, 1)
    except ValueError:
        nights = 3

    select_state = {
        "location": search_result.get("location", DEFAULT_DESTINATION),
        "check_in_date": check_in,
        "check_out_date": search_result.get("check_out_date", DEFAULT_END_DATE),
        "budget_per_night": search_result.get("budget_per_night", 0),
        "room_type": search_result.get("room_type", DEFAULT_ROOM_TYPE),
        "accommodation_options": search_result["options"],
        "selected_accommodation": None,
        "messages": [],
        "interactive_mode": state.get("interactive_mode", False),
    }
    result = select_accommodation(select_state)
    selected = result.get("selected_accommodation")

    return {
        "accommodation_result": {
            "name": selected.get("name") if selected else None,
            "type": selected.get("type") if selected else None,
            "room_type": selected.get("room_type") if selected else None,
            "price_per_night": selected.get("price_per_night") if selected else 0,
            "total_cost": selected.get("total_cost") if selected else 0,
            "nights": selected.get("nights", nights) if selected else 0,
            "rating": selected.get("rating") if selected else 0,
            "location": selected.get("location") if selected else None,
            "ai_reason": selected.get("ai_reason") if selected else None,
        },
        "messages": [
            f" 已选择住宿{arrival_info}:",
            f"   {selected.get('name', '')}" if selected else "",
        ] + result.get("messages", []),
    }


def select_attractions_phase2(state: dict) -> dict:
    search_result = state.get("attraction_search_result", {})
    accommodation_result = state.get("accommodation_result", {})

    if not search_result or not search_result.get("options"):
        return {"attraction_result": None, "messages": ["⚠️ 景点搜索无结果"]}

    try:
        start = datetime.strptime(state.get("start_date", DEFAULT_START_DATE), "%Y-%m-%d")
        end = datetime.strptime(state.get("end_date", DEFAULT_END_DATE), "%Y-%m-%d")
        duration = max((end - start).days, 1)
    except ValueError:
        duration = 3

    hotel_location = accommodation_result.get("location", "") if accommodation_result else ""
    hotel_info = f" (酒店位置: {hotel_location})" if hotel_location else ""

    search_state = {
        "location": search_result.get("location", DEFAULT_DESTINATION),
        "interests": search_result.get("interests", DEFAULT_INTERESTS),
        "visit_duration": duration,
        "must_visit": [],
        "attraction_recommendations": search_result["options"],
        "itinerary": None,
        "messages": [],
        "interactive_mode": state.get("interactive_mode", False),
    }
    result = create_itinerary(search_state)
    itinerary = result.get("itinerary")

    return {
        "attraction_result": {
            "itinerary": itinerary,
            "total_cost": itinerary.get("total_cost", 0) if itinerary else 0,
            "attraction_count": itinerary.get("attraction_count", 0) if itinerary else 0,
        },
        "messages": [f" 已安排行程{hotel_info}:"] + result.get("messages", []),
    }
