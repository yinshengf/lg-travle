"""
LangGraph 旅行规划工作流 - 状态定义
"""
from typing import TypedDict, List, Optional, Annotated
from operator import add


# ==================== 子图状态定义 ====================

class TransportationState(TypedDict):
    """交通规划子图状态"""
    origin: str  # 出发地
    destination: str  # 目的地
    budget: float  # 预算
    preferred_transport: List[str]  # 偏好交通方式
    transportation_options: List[dict]  # 可选交通方案
    selected_transportation: Optional[dict]  # 选中的交通方案
    messages: Annotated[List[str], add]  # 消息日志
    # 交互控制
    interactive_mode: bool  # 是否启用交互模式


class AccommodationState(TypedDict):
    """住宿规划子图状态"""
    location: str  # 住宿地点
    check_in_date: str  # 入住日期
    check_out_date: str  # 离店日期
    budget_per_night: float  # 每晚预算
    room_type: str  # 房间类型
    accommodation_options: List[dict]  # 可选住宿方案
    selected_accommodation: Optional[dict]  # 选中的住宿
    messages: Annotated[List[str], add]  # 消息日志
    # 交互控制
    interactive_mode: bool  # 是否启用交互模式


class AttractionState(TypedDict):
    """景点规划子图状态"""
    location: str  # 景点所在地
    interests: List[str]  # 兴趣爱好
    visit_duration: int  # 游玩天数
    must_visit: List[str]  # 必去景点
    attraction_recommendations: List[dict]  # 景点推荐
    itinerary: Optional[dict]  # 行程安排
    messages: Annotated[List[str], add]  # 消息日志
    # 交互控制
    interactive_mode: bool  # 是否启用交互模式


# ==================== 主图状态定义 ====================

class TravelPlanningState(TypedDict):
    """旅行规划主图状态"""
    # 用户输入
    user_request: str  # 用户请求
    origin: str  # 出发地
    destination: str  # 目的地
    start_date: str  # 开始日期
    end_date: str  # 结束日期
    total_budget: float  # 总预算
    interests: List[str]  # 兴趣爱好
    preferred_transport: List[str]  # 偏好交通方式
    room_type: str  # 房间类型

    # 规划结果
    needs_transportation: bool  # 是否需要交通规划
    needs_accommodation: bool  # 是否需要住宿规划
    needs_attractions: bool  # 是否需要景点规划

    # 子图结果
    transportation_result: Optional[dict]  # 交通规划结果
    accommodation_result: Optional[dict]  # 住宿规划结果
    attraction_result: Optional[dict]  # 景点规划结果

    # 搜索阶段中间结果（两阶段工作流）
    transportation_search_result: Optional[dict]  # 交通搜索结果（含 options 列表）
    accommodation_search_result: Optional[dict]  # 住宿搜索结果
    attraction_search_result: Optional[dict]  # 景点搜索结果

    # 动态预算分配（两阶段工作流）
    transport_budget: Optional[float]  # 交通预算
    hotel_budget_per_night: Optional[float]  # 每晚住宿预算
    attraction_budget: Optional[float]  # 景点预算

    # 最终结果
    final_plan: Optional[dict]  # 最终旅行计划
    messages: Annotated[List[str], add]  # 消息日志
    current_step: str  # 当前步骤

    # 交互控制
    interactive_mode: bool  # 是否启用交互模式


# ==================== 辅助类型 ====================

class PlanningResult(TypedDict):
    """规划结果"""
    success: bool
    plan: Optional[dict]
    error: Optional[str]
