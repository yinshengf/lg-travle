"""
LangGraph 旅行规划工作流 - 节点定义
支持大模型智能分析
"""
from typing import Dict, Any
from datetime import datetime

from config import (
    DEFAULT_ORIGIN,
    DEFAULT_DESTINATION,
    DEFAULT_START_DATE,
    DEFAULT_END_DATE,
    DEFAULT_TOTAL_BUDGET,
    DEFAULT_INTERESTS,
    DEFAULT_PREFERRED_TRANSPORT,
    DEFAULT_ROOM_TYPE,
)
from states import (
    TravelPlanningState,
    TransportationState,
    AccommodationState,
    AttractionState,
)
from llm import get_llm_instance, call_llm, parse_llm_json_response
from interactive import (
    display_and_confirm_transportation,
    display_and_confirm_accommodation,
)


# ==================== 主图节点 ====================

def parse_user_request(state: TravelPlanningState) -> Dict[str, Any]:
    """解析用户请求，提取规划所需信息"""
    print(f"[当前步骤] 解析用户请求: {state.get('user_request', '')}")

    user_request = state.get("user_request", "")
    llm = get_llm_instance()

    # 如果有 LLM 且用户提供了自然语言请求，尝试用 LLM 解析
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
                result = {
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
                return result
        except Exception as e:
            print(f"[LLM 解析错误] {e}")

    # 使用默认值或从状态中获取
    result = {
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

    return result


def analyze_requirements(state: TravelPlanningState) -> Dict[str, Any]:
    """分析用户需求，确定需要执行的规划分支"""
    print(f"[当前步骤] 分析规划需求")

    origin = state.get("origin", "")
    destination = state.get("destination", "")

    # 判断是否需要各种规划
    needs_transportation = origin != destination
    needs_accommodation = state.get(
        "end_date", "") != state.get("start_date", "")
    needs_attractions = True  # 默认需要景点规划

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
    """动态分配预算（两阶段工作流）

    根据行程天数调整预算比例：
    - 短途（≤2天）：交通占25%，住宿占25%，景点占50%
    - 中途（3-5天）：交通占20%，住宿占40%，景点占40%
    - 长途（>5天）：交通占15%，住宿占55%，景点占30%
    """
    from datetime import datetime

    print(f"[当前步骤] 动态分配预算")

    total = state.get("total_budget", DEFAULT_TOTAL_BUDGET)

    # 计算天数
    try:
        start = datetime.strptime(state.get("start_date", DEFAULT_START_DATE), "%Y-%m-%d")
        end = datetime.strptime(state.get("end_date", DEFAULT_END_DATE), "%Y-%m-%d")
        duration = max((end - start).days, 1)
    except ValueError:
        duration = 3

    # 根据天数分配比例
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

    # 计算总费用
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


# ==================== 交通规划子图节点 ====================

def search_transportation(state: TransportationState) -> Dict[str, Any]:
    """搜索交通方案（支持联网搜索）"""
    print(
        f"[交通子图] 搜索从 {state.get('origin')} 到 {state.get('destination')} 的交通方案")

    origin = state.get("origin", DEFAULT_ORIGIN)
    destination = state.get("destination", DEFAULT_DESTINATION)
    budget = state.get("budget", 2000)
    preferred = state.get("preferred_transport", DEFAULT_PREFERRED_TRANSPORT)

    # 尝试联网搜索
    try:
        from search import get_searcher
        searcher = get_searcher()
        if searcher:
            web_options = searcher.search_transportation(origin, destination, preferred)
            if web_options and len(web_options) > 0:
                print(f" 联网搜索找到 {len(web_options)} 个交通方案")
                # 补充缺失字段，确保后续选择节点可用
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

    # 备选：使用模拟数据
    options = []

    if "飞机" in preferred:
        options.append({
            "type": "飞机",
            "name": f"CA1234 {origin}->{destination}",
            "departure_time": "08:00",
            "arrival_time": "10:30",
            "duration": "2小时30分",
            "cost": 800,
            "available": True,
        })
        options.append({
            "type": "飞机",
            "name": f"MU5678 {origin}->{destination}",
            "departure_time": "14:00",
            "arrival_time": "16:30",
            "duration": "2小时30分",
            "cost": 650,
            "available": True,
        })

    if "高铁" in preferred:
        options.append({
            "type": "高铁",
            "name": f"G1 {origin}->{destination}",
            "departure_time": "07:00",
            "arrival_time": "11:30",
            "duration": "4小时30分",
            "cost": 553,
            "available": True,
        })
        options.append({
            "type": "高铁",
            "name": f"G5 {origin}->{destination}",
            "departure_time": "09:00",
            "arrival_time": "13:30",
            "duration": "4小时30分",
            "cost": 553,
            "available": True,
        })

    if "汽车" in preferred or not options:
        options.append({
            "type": "汽车",
            "name": f"大巴 {origin}->{destination}",
            "departure_time": "06:00",
            "arrival_time": "14:00",
            "duration": "8小时",
            "cost": 200,
            "available": True,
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
        return {
            "selected_transportation": None,
            "messages": ["⚠️ 无可用交通方案"],
        }

    # AI 预选方案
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

    # 使用交互模块展示并确认
    selected = display_and_confirm_transportation(
        options=options,
        ai_selected_idx=ai_selected_idx if 0 <= ai_selected_idx < len(
            options) else 0,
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


# ==================== 住宿规划子图节点 ====================

def search_accommodation(state: AccommodationState) -> Dict[str, Any]:
    """搜索住宿方案（支持联网搜索）"""
    print(f"[住宿子图] 搜索 {state.get('location')} 的住宿方案")

    location = state.get("location", DEFAULT_DESTINATION)
    room_type = state.get("room_type", DEFAULT_ROOM_TYPE)
    budget = state.get("budget_per_night", 500)

    # 尝试联网搜索
    try:
        from search import get_searcher
        searcher = get_searcher()
        if searcher:
            web_options = searcher.search_accommodation(
                location, room_type, budget)
            if web_options and len(web_options) > 0:
                print(f"✅ 联网搜索找到 {len(web_options)} 个住宿方案")
                return {
                    "accommodation_options": web_options,
                    "messages": [f"🔍 联网搜索找到 {len(web_options)} 个住宿方案"],
                }
    except Exception as e:
        print(f"⚠️ 联网搜索失败: {e}，使用模拟数据")

    # 备选：使用模拟数据
    options = [
        {
            "name": f"{location}书香府邸酒店",
            "type": "四星级酒店",
            "room_type": room_type,
            "price_per_night": int(budget * 0.8) if isinstance(budget, (int, float)) else 360,
            "rating": 4.8,
            "location": "市中心景区旁",
            "amenities": ["WiFi", "早餐", "停车场", "空调"],
            "info": "评分高，位置好，靠近景点"
        },
        {
            "name": f"{location}商务快捷酒店",
            "type": "三星级酒店",
            "room_type": room_type,
            "price_per_night": int(budget * 0.5) if isinstance(budget, (int, float)) else 220,
            "rating": 4.3,
            "location": "商业区",
            "amenities": ["WiFi", "空调", "24小时前台"],
            "info": "性价比高，交通便利"
        },
        {
            "name": f"{location}特色民宿",
            "type": "精品民宿",
            "room_type": room_type,
            "price_per_night": int(budget * 0.6) if isinstance(budget, (int, float)) else 280,
            "rating": 4.6,
            "location": "古街附近",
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

    # 计算住宿天数
    try:
        start = datetime.strptime(check_in, "%Y-%m-%d")
        end = datetime.strptime(check_out, "%Y-%m-%d")
        nights = (end - start).days
    except ValueError:
        nights = 5

    if not options:
        return {
            "selected_accommodation": None,
            "messages": ["⚠️ 无可用住宿方案"],
        }

    # AI 预选方案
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

    # 使用交互模块展示并确认
    selected = display_and_confirm_accommodation(
        options=options,
        nights=nights,
        ai_selected_idx=ai_selected_idx if 0 <= ai_selected_idx < len(
            options) else 0,
        ai_reason=ai_reason,
        interactive=interactive
    )

    return {
        "selected_accommodation": selected,
        "messages": [
            f"✅ 已选择住宿方案: {selected.get('name', '') if selected else '无'}",
            f"   选择方式: {selected.get('selection_mode', '未知') if selected else 'N/A'}",
            f"   入住 {nights} 晚，总费用: ¥{selected.get('total_cost', 0):.2f}" if selected and selected.get(
                'total_cost') else "",
        ],
    }


# ==================== 景点规划子图节点 ====================

def search_attractions(state: AttractionState) -> Dict[str, Any]:
    """搜索景点（支持联网搜索）"""
    print(f"[景点子图] 搜索 {state.get('location')} 的景点")

    location = state.get("location", DEFAULT_DESTINATION)
    interests = state.get("interests", DEFAULT_INTERESTS)

    # 尝试联网搜索
    try:
        from search import get_searcher
        searcher = get_searcher()
        if searcher:
            web_attractions = searcher.search_attractions(location, interests)
            if web_attractions and len(web_attractions) > 0:
                print(f"✅ 联网搜索找到 {len(web_attractions)} 个景点")
                return {
                    "attraction_recommendations": web_attractions,
                    "messages": [f"🔍 联网搜索找到 {len(web_attractions)} 个景点"],
                }
    except Exception as e:
        print(f"⚠️ 联网搜索失败: {e}，使用模拟数据")

    # 模拟景点数据库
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
            {"name": "外滩", "type": "文化", "rating": 4.9,
                "duration": "2-3小时", "cost": 0},
            {"name": "东方明珠", "type": "地标", "rating": 4.7,
                "duration": "2-3小时", "cost": 220},
            {"name": "豫园", "type": "文化", "rating": 4.6,
                "duration": "2小时", "cost": 40},
            {"name": "南京路步行街", "type": "购物", "rating": 4.5,
                "duration": "3小时", "cost": 0},
            {"name": "田子坊", "type": "文化", "rating": 4.4,
                "duration": "2小时", "cost": 0},
            {"name": "新天地", "type": "美食", "rating": 4.5,
                "duration": "2-3小时", "cost": 0},
            {"name": "上海迪士尼", "type": "娱乐", "rating": 4.8,
                "duration": "1天", "cost": 475},
            {"name": "上海博物馆", "type": "文化", "rating": 4.7,
                "duration": "3小时", "cost": 0},
        ],
        "北京": [
            {"name": "故宫", "type": "文化", "rating": 4.9,
                "duration": "半天", "cost": 60},
            {"name": "长城", "type": "文化", "rating": 4.9,
                "duration": "1天", "cost": 45},
            {"name": "天坛", "type": "文化", "rating": 4.7,
                "duration": "2-3小时", "cost": 15},
            {"name": "颐和园", "type": "文化", "rating": 4.8,
                "duration": "半天", "cost": 30},
            {"name": "王府井", "type": "购物", "rating": 4.5,
                "duration": "2-3小时", "cost": 0},
            {"name": "南锣鼓巷", "type": "美食", "rating": 4.4,
                "duration": "2小时", "cost": 0},
        ],
    }

    # 获取该城市的景点
    city_attractions = all_attractions.get(location, [])

    # 根据兴趣筛选
    filtered = [
        a for a in city_attractions
        if any(interest in a["type"] for interest in interests) or a["type"] in interests
    ]

    # 如果没有匹配的，返回所有景点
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

    # 如果有 LLM，使用 AI 智能安排行程
    if llm and attractions:
        system_prompt = """你是一个旅行行程规划专家。请根据景点信息和用户兴趣，安排每日行程。

要求：
1. 只返回纯 JSON，不要任何解释或额外文字
2. 不要使用 markdown 代码块
3. 返回格式紧凑，示例：{"days":[{"day":1,"attractions":["景点名"]}],"reason":"理由"}

每天安排 2 个景点，按类型搭配。"""

        # 简化景点描述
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
                    day_num = day_plan.get("day", len(itinerary["days"])+1)
                    day_attractions = []
                    day_cost = 0

                    for name in day_plan.get("attractions", []):
                        # 查找景点详情
                        attr = next(
                            (a for a in attractions if a.get("name") == name), None)
                        if attr:
                            day_attractions.append(attr)
                            day_cost += attr.get("cost", 0)
                            attraction_count += 1

                    itinerary["days"].append({
                        "day": day_num,
                        "attractions": day_attractions,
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

    # 按评分排序
    sorted_attractions = sorted(
        attractions, key=lambda x: x.get("rating", 0), reverse=True)

    # 确保必去景点包含在内
    final_attractions = []
    for a in sorted_attractions:
        if a["name"] in must_visit:
            final_attractions.insert(0, a)
        elif len(final_attractions) < duration * 2:  # 每天约2个景点
            final_attractions.append(a)

    # 按天分配景点
    itinerary = {"days": []}
    for day in range(duration):
        day_plan = {
            "day": day + 1,
            "attractions": final_attractions[day * 2: (day + 1) * 2],
            "total_cost": sum(a.get("cost", 0) for a in final_attractions[day * 2: (day + 1) * 2]),
        }
        itinerary["days"].append(day_plan)

    itinerary["total_cost"] = sum(a.get("cost", 0)
                                  for a in final_attractions[:duration * 2])
    itinerary["attraction_count"] = len(final_attractions[:duration * 2])

    return {
        "itinerary": itinerary,
        "messages": [f"✅ 已创建 {duration} 天行程，包含 {itinerary['attraction_count']} 个景点"],
    }
