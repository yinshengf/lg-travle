"""
核心节点：解析请求、需求分析、预算分配、合并结果
"""
from typing import Dict, Any
from datetime import datetime

from travel_planner.config import (
    DEFAULT_ORIGIN,
    DEFAULT_DESTINATION,
    DEFAULT_START_DATE,
    DEFAULT_END_DATE,
    DEFAULT_TOTAL_BUDGET,
    DEFAULT_INTERESTS,
    DEFAULT_PREFERRED_TRANSPORT,
    DEFAULT_ROOM_TYPE,
)
from travel_planner.states import (
    TravelPlanningState,
)
from travel_planner.services.llm import get_llm_instance, call_llm, parse_llm_json_response


def parse_user_request(state: TravelPlanningState) -> Dict[str, Any]:
    """解析用户请求，提取规划所需信息"""
    print(f"[当前步骤] 解析用户请求: {state.get('user_request', '')}")

    user_request = state.get("user_request", "")
    llm = get_llm_instance()

    if llm and user_request:
        system_prompt = """你是一个旅行规划助手。请从用户的请求中提取信息并返回 JSON。

要求：
1. 只返回纯 JSON 对象，不要任何解释、注释或额外文字
2. 不要使用 markdown 代码块格式（不要 ```json）
3. JSON 必须是有效格式，可直接解析

返回格式示例：
{"origin":"北京","destination":"上海","start_date":"2025-05-10","end_date":"2025-05-15","total_budget":10000,"interests":["文化","美食"],"preferred_transport":["飞机","高铁"],"room_type":"标准间"}

字段说明：
- origin: 出发地（城市名）
- destination: 目的地（城市名）
- start_date: 出发日期（YYYY-MM-DD）
- end_date: 返回日期（YYYY-MM-DD）
- total_budget: 总预算（数字）
- interests: 兴趣爱好列表
- preferred_transport: 交通方式列表（飞机/高铁/汽车）
- room_type: 房型

如果用户未提及某项，使用合理默认值。"""

        try:
            response = call_llm(user_request, system_prompt)
            parsed = parse_llm_json_response(response)
            if "origin" in parsed or "destination" in parsed:
                return {
                    "origin": parsed.get("origin", state.get("origin", DEFAULT_ORIGIN)),
                    "destination": parsed.get("destination", state.get("destination", DEFAULT_DESTINATION)),
                    "start_date": parsed.get("start_date", state.get("start_date", DEFAULT_START_DATE)),
                    "end_date": parsed.get("end_date", state.get("end_date", DEFAULT_END_DATE)),
                    "total_budget": float(parsed.get("total_budget", state.get("total_budget", DEFAULT_TOTAL_BUDGET))),
                    "interests": parsed.get("interests", state.get("interests", DEFAULT_INTERESTS)),
                    "preferred_transport": parsed.get("preferred_transport", state.get("preferred_transport", DEFAULT_PREFERRED_TRANSPORT)),
                    "room_type": parsed.get("room_type", state.get("room_type", DEFAULT_ROOM_TYPE)),
                    "messages": ["✅ 已通过 AI 解析用户请求"],
                    "current_step": "parse_user_request",
                }
        except Exception as e:
            print(f"[LLM 解析错误] {e}")

    return {
        "origin": state.get("origin", DEFAULT_ORIGIN),
        "destination": state.get("destination", DEFAULT_DESTINATION),
        "start_date": state.get("start_date", DEFAULT_START_DATE),
        "end_date": state.get("end_date", DEFAULT_END_DATE),
        "total_budget": state.get("total_budget", DEFAULT_TOTAL_BUDGET),
        "interests": state.get("interests", DEFAULT_INTERESTS),
        "preferred_transport": state.get("preferred_transport", DEFAULT_PREFERRED_TRANSPORT),
        "room_type": state.get("room_type", DEFAULT_ROOM_TYPE),
        "messages": ["✅ 已解析用户请求"],
        "current_step": "parse_user_request",
    }


def analyze_requirements(state: TravelPlanningState) -> Dict[str, Any]:
    """分析用户需求，确定需要执行的规划分支"""
    print(f"[当前步骤] 分析规划需求")

    origin = state.get("origin", "")
    destination = state.get("destination", "")

    needs_transportation = origin != destination
    needs_accommodation = state.get("end_date", "") != state.get("start_date", "")
    needs_attractions = True

    return {
        "needs_transportation": needs_transportation,
        "needs_accommodation": needs_accommodation,
        "needs_attractions": needs_attractions,
        "messages": [
            f"📋 需求分析完成:",
            f"   - 交通规划: {'需要' if needs_transportation else '不需要'}",
            f"   - 住宿规划: {'需要' if needs_accommodation else '不需要'}",
            f"   - 景点规划: {'需要' if needs_attractions else '不需要'}"
        ],
        "current_step": "analyze_requirements",
    }


def allocate_budget(state: TravelPlanningState) -> Dict[str, Any]:
    """动态分配预算（两阶段工作流）"""
    print(f"[当前步骤] 动态分配预算")

    total = state.get("total_budget", DEFAULT_TOTAL_BUDGET)

    try:
        start = datetime.strptime(state.get("start_date", DEFAULT_START_DATE), "%Y-%m-%d")
        end = datetime.strptime(state.get("end_date", DEFAULT_END_DATE), "%Y-%m-%d")
        duration = max((end - start).days, 1)
    except ValueError:
        duration = 3

    if duration <= 2:
        trans_pct, hotel_pct, attr_pct = 0.25, 0.25, 0.50
    elif duration <= 5:
        trans_pct, hotel_pct, attr_pct = 0.20, 0.40, 0.40
    else:
        trans_pct, hotel_pct, attr_pct = 0.15, 0.55, 0.30

    transport_budget = total * trans_pct
    hotel_total = total * hotel_pct
    hotel_budget_per_night = hotel_total / duration
    attraction_budget = total * attr_pct

    return {
        "transport_budget": transport_budget,
        "hotel_budget_per_night": hotel_budget_per_night,
        "attraction_budget": attraction_budget,
        "messages": [
            f"💰 预算分配完成（{duration}天行程）:",
            f"   - 交通: ¥{transport_budget:.0f} ({trans_pct*100:.0f}%)",
            f"   - 住宿: ¥{hotel_total:.0f} ({hotel_pct*100:.0f}%) = ¥{hotel_budget_per_night:.0f}/晚",
            f"   - 景点: ¥{attraction_budget:.0f} ({attr_pct*100:.0f}%)",
        ],
        "current_step": "allocate_budget",
    }


def merge_results(state: TravelPlanningState) -> Dict[str, Any]:
    """合并各子图结果，生成最终旅行计划"""
    print(f"[当前步骤] 合并规划结果")

    final_plan = {
        "trip_overview": {
            "origin": state.get("origin"),
            "destination": state.get("destination"),
            "start_date": state.get("start_date"),
            "end_date": state.get("end_date"),
            "total_budget": state.get("total_budget"),
        },
        "transportation": state.get("transportation_result"),
        "accommodation": state.get("accommodation_result"),
        "attractions": state.get("attraction_result"),
        "total_estimated_cost": 0.0,
    }

    total_cost = 0.0
    if final_plan["transportation"]:
        total_cost += final_plan["transportation"].get("cost", 0)
    if final_plan["accommodation"]:
        total_cost += final_plan["accommodation"].get("total_cost", 0)

    final_plan["total_estimated_cost"] = total_cost

    return {
        "final_plan": final_plan,
        "messages": [
            f"✅ 旅行计划生成完成！",
            f"   预估总费用: ¥{total_cost:.2f}"
        ],
        "current_step": "merge_results",
    }
