"""
交通规划节点：搜索 + 选择
"""
from typing import Dict, Any

from travel_planner.config import (
    DEFAULT_ORIGIN, DEFAULT_DESTINATION, DEFAULT_PREFERRED_TRANSPORT,
)
from travel_planner.states import TransportationState
from travel_planner.services.llm import get_llm_instance, call_llm, parse_llm_json_response
from travel_planner.utils.interactive import display_and_confirm_transportation


def search_transportation(state: TransportationState) -> Dict[str, Any]:
    """搜索交通方案（支持联网搜索）"""
    print(f"[交通子图] 搜索从 {state.get('origin')} 到 {state.get('destination')} 的交通方案")

    origin = state.get("origin", DEFAULT_ORIGIN)
    destination = state.get("destination", DEFAULT_DESTINATION)
    budget = state.get("budget", 2000)
    preferred = state.get("preferred_transport", DEFAULT_PREFERRED_TRANSPORT)

    try:
        from travel_planner.services.search import get_searcher
        searcher = get_searcher()
        if searcher:
            web_options = searcher.search_transportation(origin, destination, preferred)
            if web_options and len(web_options) > 0:
                print(f" 联网搜索找到 {len(web_options)} 个交通方案")
                for opt in web_options:
                    opt.setdefault("departure_time", "未知")
                    opt.setdefault("arrival_time", "未知")
                    opt.setdefault("duration", "未知")
                    opt.setdefault("cost", 0)
                    opt.setdefault("available", True)
                return {
                    "transportation_options": web_options,
                    "messages": [f" 联网搜索找到 {len(web_options)} 个交通方案"],
                }
    except Exception as e:
        print(f" 联网搜索失败: {e}，使用模拟数据")

    options = []
    if "飞机" in preferred:
        options.append({
            "type": "飞机", "name": f"CA1234 {origin}->{destination}",
            "departure_time": "08:00", "arrival_time": "10:30",
            "duration": "2小时30分", "cost": 800, "available": True,
        })
        options.append({
            "type": "飞机", "name": f"MU5678 {origin}->{destination}",
            "departure_time": "14:00", "arrival_time": "16:30",
            "duration": "2小时30分", "cost": 650, "available": True,
        })
    if "高铁" in preferred:
        options.append({
            "type": "高铁", "name": f"G1 {origin}->{destination}",
            "departure_time": "07:00", "arrival_time": "11:30",
            "duration": "4小时30分", "cost": 553, "available": True,
        })
        options.append({
            "type": "高铁", "name": f"G5 {origin}->{destination}",
            "departure_time": "09:00", "arrival_time": "13:30",
            "duration": "4小时30分", "cost": 553, "available": True,
        })
    if "汽车" in preferred or not options:
        options.append({
            "type": "汽车", "name": f"大巴 {origin}->{destination}",
            "departure_time": "06:00", "arrival_time": "14:00",
            "duration": "8小时", "cost": 200, "available": True,
        })

    return {
        "transportation_options": options,
        "messages": [f"🔍 找到 {len(options)} 个交通方案"],
    }


def select_transportation(state: TransportationState) -> Dict[str, Any]:
    """选择最佳交通方案（支持用户交互确认）"""
    print(f"[交通子图] 选择最佳交通方案")

    options = state.get("transportation_options", [])
    budget = state.get("budget", 2000)
    origin = state.get("origin", DEFAULT_ORIGIN)
    destination = state.get("destination", DEFAULT_DESTINATION)
    interactive = state.get("interactive_mode", False)
    llm = get_llm_instance()

    if not options:
        return {"selected_transportation": None, "messages": ["⚠️ 无可用交通方案"]}

    ai_selected_idx = 0
    ai_reason = "默认选择"

    if llm:
        system_prompt = """你是一个交通规划专家。请根据用户需求选择最佳交通方案。

要求：
1. 只返回纯 JSON，不要任何解释或额外文字
2. 不要使用 markdown 代码块
3. 返回格式：{"selected_index":0,"reason":"简短理由"}

selected_index 是方案索引（从 0 开始），reason 是一句话说明选择理由。"""

        options_summary = []
        for i, o in enumerate(options):
            cost = o.get('cost', '未知')
            dep_time = o.get('departure_time', '未知')
            arr_time = o.get('arrival_time', '未知')
            info = o.get('info', '')[:50] if o.get('info') else ''
            options_summary.append(
                f"[{i}] {o.get('type', '未知')}: {o.get('name', '未知')}, 价格¥{cost}, 时间{dep_time}-{arr_time} {info}")
        options_desc = "\n".join(options_summary)

        prompt = f"""出发地: {origin}
目的地: {destination}
预算: ¥{budget}

可选方案:
{options_desc}

请选择最合适的方案，返回 JSON。"""

        try:
            response = call_llm(prompt, system_prompt)
            result = parse_llm_json_response(response)
            if "selected_index" in result:
                ai_selected_idx = result.get("selected_index", 0)
                ai_reason = result.get("reason", "AI 推荐")
        except Exception as e:
            print(f"[LLM 选择错误] {e}")

    selected = display_and_confirm_transportation(
        options=options,
        ai_selected_idx=ai_selected_idx if 0 <= ai_selected_idx < len(options) else 0,
        ai_reason=ai_reason,
        interactive=interactive
    )

    return {
        "selected_transportation": selected,
        "messages": [
            f"✅ 已选择交通方案: {selected.get('name', '') if selected else '无'}",
            f"   选择方式: {selected.get('selection_mode', '未知') if selected else 'N/A'}",
        ],
    }
