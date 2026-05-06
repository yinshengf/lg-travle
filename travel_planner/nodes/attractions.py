"""
景点规划节点：搜索 + 行程创建
"""
from typing import Dict, Any

from travel_planner.config import DEFAULT_DESTINATION, DEFAULT_INTERESTS
from travel_planner.states import AttractionState
from travel_planner.services.llm import get_llm_instance, call_llm, parse_llm_json_response


def search_attractions(state: AttractionState) -> Dict[str, Any]:
    """搜索景点（支持联网搜索）"""
    print(f"[景点子图] 搜索 {state.get('location')} 的景点")

    location = state.get("location", DEFAULT_DESTINATION)
    interests = state.get("interests", DEFAULT_INTERESTS)

    try:
        from travel_planner.services.search import get_searcher
        searcher = get_searcher()
        if searcher:
            web_attractions = searcher.search_attractions(location, interests)
            if web_attractions and len(web_attractions) > 0:
                return {
                    "attraction_recommendations": web_attractions,
                    "messages": [f"🔍 联网搜索找到 {len(web_attractions)} 个景点"],
                }
    except Exception as e:
        print(f"⚠️ 联网搜索失败: {e}，使用模拟数据")

    all_attractions = {
        "镇江": [
            {"name": "金山寺", "type": "历史文化", "rating": 4.8, "duration": "2-3小时",
                "cost": 65, "description": "江南四大名寺之一，白娘子水漫金山传说地"},
            {"name": "焦山", "type": "自然景观", "rating": 4.7, "duration": "半天",
                "cost": 60, "description": "长江中唯一完全在水中岛屿，碑林闻名"},
            {"name": "北固山", "type": "历史文化", "rating": 4.6, "duration": "2小时",
                "cost": 40, "description": "三国东吴铁瓮城遗址，辛弃疾词中名地"},
            {"name": "西津渡古街", "type": "历史文化", "rating": 4.7,
                "duration": "2-3小时", "cost": 0, "description": "千年古渡，保存完好的历史街区"},
            {"name": "中国醋文化博物馆", "type": "文化", "rating": 4.5,
                "duration": "1-2小时", "cost": 30, "description": "了解镇江香醋文化，品尝正宗香醋"},
            {"name": "南山", "type": "自然景观", "rating": 4.6, "duration": "半天",
                "cost": 30, "description": "镇江城南风景区，文宗阁所在地"},
        ],
        "上海": [
            {"name": "外滩", "type": "文化", "rating": 4.9, "duration": "2-3小时", "cost": 0},
            {"name": "东方明珠", "type": "地标", "rating": 4.7, "duration": "2-3小时", "cost": 220},
            {"name": "豫园", "type": "文化", "rating": 4.6, "duration": "2小时", "cost": 40},
            {"name": "南京路步行街", "type": "购物", "rating": 4.5, "duration": "3小时", "cost": 0},
            {"name": "田子坊", "type": "文化", "rating": 4.4, "duration": "2小时", "cost": 0},
            {"name": "新天地", "type": "美食", "rating": 4.5, "duration": "2-3小时", "cost": 0},
            {"name": "上海迪士尼", "type": "娱乐", "rating": 4.8, "duration": "1天", "cost": 475},
            {"name": "上海博物馆", "type": "文化", "rating": 4.7, "duration": "3小时", "cost": 0},
        ],
        "北京": [
            {"name": "故宫", "type": "文化", "rating": 4.9, "duration": "半天", "cost": 60},
            {"name": "长城", "type": "文化", "rating": 4.9, "duration": "1天", "cost": 45},
            {"name": "天坛", "type": "文化", "rating": 4.7, "duration": "2-3小时", "cost": 15},
            {"name": "颐和园", "type": "文化", "rating": 4.8, "duration": "半天", "cost": 30},
            {"name": "王府井", "type": "购物", "rating": 4.5, "duration": "2-3小时", "cost": 0},
            {"name": "南锣鼓巷", "type": "美食", "rating": 4.4, "duration": "2小时", "cost": 0},
        ],
    }

    city_attractions = all_attractions.get(location, [])
    filtered = [
        a for a in city_attractions
        if any(interest in a["type"] for interest in interests) or a["type"] in interests
    ]
    if not filtered:
        filtered = city_attractions

    return {
        "attraction_recommendations": filtered,
        "messages": [f"🔍 找到 {len(filtered)} 个推荐景点"],
    }


def create_itinerary(state: AttractionState) -> Dict[str, Any]:
    """创建行程安排"""
    print(f"[景点子图] 创建行程安排")

    attractions = state.get("attraction_recommendations", [])
    duration = state.get("visit_duration", 3)
    must_visit = state.get("must_visit", [])
    interests = state.get("interests", [])
    location = state.get("location", DEFAULT_DESTINATION)
    llm = get_llm_instance()

    if llm and attractions:
        system_prompt = """你是一个旅行行程规划专家。请根据景点信息和用户兴趣，安排每日行程。

要求：
1. 只返回纯 JSON，不要任何解释或额外文字
2. 不要使用 markdown 代码块
3. 返回格式紧凑，示例：{"days":[{"day":1,"attractions":["景点名"]}],"reason":"理由"}

每天安排 2 个景点，按类型搭配。"""

        attractions_summary = [
            f"{a['name']}({a['type']},评分{a['rating']},¥{a['cost']})" for a in attractions]
        attractions_desc = ", ".join(attractions_summary)

        prompt = f"""目的地: {location}
游玩天数: {duration}天
用户兴趣: {interests}
必去景点: {must_visit}
可选景点: {attractions_desc}

请安排每日行程，返回 JSON。"""

        try:
            response = call_llm(prompt, system_prompt)
            result = parse_llm_json_response(response)
            if "days" in result:
                itinerary = {"days": [], "ai_reason": result.get("reason", "")}
                total_cost = 0
                attraction_count = 0

                for day_plan in result.get("days", []):
                    day_num = day_plan.get("day", len(itinerary["days"]) + 1)
                    day_attrs = []
                    day_cost = 0

                    for name in day_plan.get("attractions", []):
                        attr = next(
                            (a for a in attractions if a.get("name") == name), None)
                        if attr:
                            day_attrs.append(attr)
                            day_cost += attr.get("cost", 0)
                            attraction_count += 1

                    itinerary["days"].append({
                        "day": day_num,
                        "attractions": day_attrs,
                        "total_cost": day_cost,
                        "description": day_plan.get("description", ""),
                    })
                    total_cost += day_cost

                itinerary["total_cost"] = total_cost
                itinerary["attraction_count"] = attraction_count

                return {
                    "itinerary": itinerary,
                    "messages": [
                        f"✅ AI 已创建 {len(itinerary['days'])} 天行程，包含 {attraction_count} 个景点",
                        f"   安排理由: {itinerary.get('ai_reason', '优化路线')}",
                    ],
                }
        except Exception as e:
            print(f"[LLM 行程安排错误] {e}")

    sorted_attractions = sorted(attractions, key=lambda x: x.get("rating", 0), reverse=True)

    final_attractions = []
    for a in sorted_attractions:
        if a["name"] in must_visit:
            final_attractions.insert(0, a)
        elif len(final_attractions) < duration * 2:
            final_attractions.append(a)

    itinerary = {"days": []}
    for day in range(duration):
        day_plan = {
            "day": day + 1,
            "attractions": final_attractions[day * 2: (day + 1) * 2],
            "total_cost": sum(a.get("cost", 0) for a in final_attractions[day * 2: (day + 1) * 2]),
        }
        itinerary["days"].append(day_plan)

    itinerary["total_cost"] = sum(a.get("cost", 0) for a in final_attractions[:duration * 2])
    itinerary["attraction_count"] = len(final_attractions[:duration * 2])

    return {
        "itinerary": itinerary,
        "messages": [f"✅ 已创建 {duration} 天行程，包含 {itinerary['attraction_count']} 个景点"],
    }
