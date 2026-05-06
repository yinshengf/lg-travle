"""
住宿规划节点：搜索 + 选择
"""
from typing import Dict, Any
from datetime import datetime

from travel_planner.config import (
    DEFAULT_DESTINATION, DEFAULT_START_DATE, DEFAULT_END_DATE, DEFAULT_ROOM_TYPE,
)
from travel_planner.states import AccommodationState
from travel_planner.services.llm import get_llm_instance, call_llm, parse_llm_json_response
from travel_planner.utils.interactive import display_and_confirm_accommodation


def search_accommodation(state: AccommodationState) -> Dict[str, Any]:
    """搜索住宿方案（支持联网搜索）"""
    print(f"[住宿子图] 搜索 {state.get('location')} 的住宿方案")

    location = state.get("location", DEFAULT_DESTINATION)
    room_type = state.get("room_type", DEFAULT_ROOM_TYPE)
    budget = state.get("budget_per_night", 500)

    try:
        from travel_planner.services.search import get_searcher
        searcher = get_searcher()
        if searcher:
            web_options = searcher.search_accommodation(location, room_type, budget)
            if web_options and len(web_options) > 0:
                return {
                    "accommodation_options": web_options,
                    "messages": [f"🔍 联网搜索找到 {len(web_options)} 个住宿方案"],
                }
    except Exception as e:
        print(f"⚠️ 联网搜索失败: {e}，使用模拟数据")

    options = [
        {
            "name": f"{location}书香府邸酒店", "type": "四星级酒店",
            "room_type": room_type,
            "price_per_night": int(budget * 0.8) if isinstance(budget, (int, float)) else 360,
            "rating": 4.8, "location": "市中心景区旁",
            "amenities": ["WiFi", "早餐", "停车场", "空调"],
            "info": "评分高，位置好，靠近景点"
        },
        {
            "name": f"{location}商务快捷酒店", "type": "三星级酒店",
            "room_type": room_type,
            "price_per_night": int(budget * 0.5) if isinstance(budget, (int, float)) else 220,
            "rating": 4.3, "location": "商业区",
            "amenities": ["WiFi", "空调", "24小时前台"],
            "info": "性价比高，交通便利"
        },
        {
            "name": f"{location}特色民宿", "type": "精品民宿",
            "room_type": room_type,
            "price_per_night": int(budget * 0.6) if isinstance(budget, (int, float)) else 280,
            "rating": 4.6, "location": "古街附近",
            "amenities": ["WiFi", "早餐", "花园", "茶室"],
            "info": "环境优雅，体验当地文化"
        },
    ]

    return {
        "accommodation_options": options,
        "messages": [f" 找到 {len(options)} 个住宿方案（模拟数据）"],
    }


def select_accommodation(state: AccommodationState) -> Dict[str, Any]:
    """选择最佳住宿方案（支持用户交互确认）"""
    print(f"[住宿子图] 选择最佳住宿方案")

    options = state.get("accommodation_options", [])
    budget = state.get("budget_per_night", 500)
    check_in = state.get("check_in_date", DEFAULT_START_DATE)
    check_out = state.get("check_out_date", DEFAULT_END_DATE)
    location = state.get("location", DEFAULT_DESTINATION)
    room_type = state.get("room_type", DEFAULT_ROOM_TYPE)
    interactive = state.get("interactive_mode", False)
    llm = get_llm_instance()

    try:
        start = datetime.strptime(check_in, "%Y-%m-%d")
        end = datetime.strptime(check_out, "%Y-%m-%d")
        nights = (end - start).days
    except ValueError:
        nights = 5

    if not options:
        return {"selected_accommodation": None, "messages": ["⚠️ 无可用住宿方案"]}

    ai_selected_idx = 0
    ai_reason = "默认选择"

    if llm:
        system_prompt = """你是一个住宿规划专家。请根据用户需求选择最佳住宿方案。

要求：
1. 只返回纯 JSON，不要任何解释或额外文字
2. 不要使用 markdown 代码块
3. 返回格式：{"selected_index":0,"reason":"简短理由"}

selected_index 是方案索引（从 0 开始），reason 是一句话说明选择理由。"""

        options_summary = []
        for i, o in enumerate(options):
            price = o.get('price_per_night', '未知')
            rating = o.get('rating', '未知')
            loc = o.get('location', '未知')
            info = o.get('info', '')[:50] if o.get('info') else ''
            options_summary.append(
                f"[{i}] {o.get('name', '未知')}: {o.get('type', '未知')}, ¥{price}/晚, 评分{rating}, {loc} {info}")
        options_desc = "\n".join(options_summary)

        prompt = f"""地点: {location}
房型需求: {room_type}
每晚预算: ¥{budget}
入住天数: {nights}晚

可选方案:
{options_desc}

请选择最合适的住宿方案，返回 JSON。"""

        try:
            response = call_llm(prompt, system_prompt)
            result = parse_llm_json_response(response)
            if "selected_index" in result:
                ai_selected_idx = result.get("selected_index", 0)
                ai_reason = result.get("reason", "AI 推荐")
        except Exception as e:
            print(f"[LLM 选择错误] {e}")

    selected = display_and_confirm_accommodation(
        options=options,
        nights=nights,
        ai_selected_idx=ai_selected_idx if 0 <= ai_selected_idx < len(options) else 0,
        ai_reason=ai_reason,
        interactive=interactive
    )

    return {
        "selected_accommodation": selected,
        "messages": [
            f"✅ 已选择住宿方案: {selected.get('name', '') if selected else '无'}",
            f"   选择方式: {selected.get('selection_mode', '未知') if selected else 'N/A'}",
            f"   入住 {nights} 晚，总费用: ¥{selected.get('total_cost', 0):.2f}" if selected and selected.get('total_cost') else "",
        ],
    }
