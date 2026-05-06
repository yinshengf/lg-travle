"""
旅行规划工作流 Web 应用
使用 Streamlit 构建交互式界面
"""
import sys
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import streamlit as st

# 导入工作流相关模块
from travel_planner.graphs.main import get_compiled_graph, get_compiled_two_phase_graph
from travel_planner.states import TravelPlanningState
from travel_planner.utils.visualize import get_mermaid_code, generate_html_report, print_ascii_graph


# 页面配置
st.set_page_config(
    page_title="AI 旅行规划助手",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义 CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .result-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }
    .success-box {
        background: #d4edda;
        border: 1px solid #c3e6cb;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """初始化会话状态"""
    if 'workflow_result' not in st.session_state:
        st.session_state.workflow_result = None
    if 'is_running' not in st.session_state:
        st.session_state.is_running = False
    # 交互式工作流状态
    if 'step' not in st.session_state:
        # input, transport, accommodation, attractions, result
        st.session_state.step = 'input'
    if 'user_input' not in st.session_state:
        st.session_state.user_input = {}
    if 'transport_options' not in st.session_state:
        st.session_state.transport_options = []
    if 'selected_transport' not in st.session_state:
        st.session_state.selected_transport = None
    if 'accommodation_options' not in st.session_state:
        st.session_state.accommodation_options = []
    if 'selected_accommodation' not in st.session_state:
        st.session_state.selected_accommodation = None
    if 'attraction_result' not in st.session_state:
        st.session_state.attraction_result = None


def run_workflow(origin, destination, budget, preferences, start_date, end_date, room_type="标准间"):
    """运行旅行规划工作流"""
    try:
        # 解析偏好（格式: "高铁,四星级,自然景观,历史文化"）
        prefs = [p.strip() for p in preferences.split(",") if p.strip()]
        preferred_transport = [p for p in prefs if p in ("飞机", "高铁", "汽车")] or ["飞机", "高铁"]
        interests = [p for p in prefs if p not in ("飞机", "高铁", "汽车", "四星级", "三星级", "标准间", "大床房", "豪华套房", "青旅床位")] or ["文化", "美食", "购物"]

        initial_state: TravelPlanningState = {
            "user_request": f"从{origin}到{destination}的旅行",
            "origin": origin,
            "destination": destination,
            "start_date": str(start_date),
            "end_date": str(end_date),
            "total_budget": float(budget),
            "interests": interests,
            "preferred_transport": preferred_transport,
            "room_type": room_type,
            "needs_transportation": True,
            "needs_accommodation": True,
            "needs_attractions": True,
            "transportation_result": None,
            "accommodation_result": None,
            "attraction_result": None,
            "final_plan": None,
            "messages": [],
            "current_step": "",
            "interactive_mode": False,
        }

        # 获取编译后的图
        compiled_graph = get_compiled_graph()

        # 执行工作流
        with st.spinner("🤖 AI 正在为您规划旅行，请稍候..."):
            result = compiled_graph.invoke(initial_state)

        return result

    except Exception as e:
        st.error(f"❌ 工作流执行失败: {str(e)}")
        return None


def display_result(result):
    """显示规划结果"""
    if not result:
        return

    final_plan = result.get("final_plan", {})

    # 成功提示
    st.success("✅ 旅行规划完成！")

    # 创建结果展示区域
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### 🚗 交通方案")
        if final_plan.get("transportation"):
            trans = final_plan["transportation"]
            st.info(f"""
            **类型**: {trans.get('type', 'N/A')}  
            **班次**: {trans.get('name', 'N/A')}  
            **出发时间**: {trans.get('departure_time', 'N/A')}  
            **到达时间**: {trans.get('arrival_time', 'N/A')}  
            **费用**: ¥{trans.get('cost', 'N/A')}
            """)
        else:
            st.warning("暂无交通方案")

    with col2:
        st.markdown("### 🏨 住宿方案")
        if final_plan.get("accommodation"):
            acc = final_plan["accommodation"]
            hotels = acc.get("hotels", [])
            if hotels:
                hotel = hotels[0]
                st.info(f"""
                **酒店**: {hotel.get('name', 'N/A')}  
                **星级**: {hotel.get('star_rating', 'N/A')}  
                **价格**: ¥{hotel.get('price_per_night', 'N/A')}/晚  
                **评分**: {hotel.get('rating', 'N/A')}  
                **位置**: {hotel.get('location', 'N/A')}
                """)
        else:
            st.warning("暂无住宿方案")

    with col3:
        st.markdown("### 🎯 景点推荐")
        if final_plan.get("attractions"):
            attrs = final_plan["attractions"].get("attractions", [])
            if attrs:
                for i, attr in enumerate(attrs[:3], 1):
                    st.success(f"""
                    **{i}. {attr.get('name', 'N/A')}**  
                    类型: {attr.get('type', 'N/A')}  
                    门票: ¥{attr.get('cost', 'N/A')}
                    """)
        else:
            st.warning("暂无景点推荐")

    # 总费用
    st.markdown("---")
    total_cost = final_plan.get("total_cost", 0)
    budget = result.get("budget", 0)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("💰 总费用", f"¥{total_cost:.2f}")
    with col2:
        st.metric("💳 预算", f"¥{budget:.2f}")
    with col3:
        remaining = budget - total_cost
        st.metric("💵 剩余", f"¥{remaining:.2f}",
                  delta=f"{(remaining/budget*100 if budget > 0 else 0):.1f}%")


def display_workflow_visualization():
    """显示工作流可视化"""
    st.markdown("---")
    st.markdown("### 📊 工作流可视化")

    # 生成 ASCII 图
    import io
    import sys
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()
    print_ascii_graph()
    ascii_output = sys.stdout.getvalue()
    sys.stdout = old_stdout

    st.markdown("#### 工作流结构")
    st.text(ascii_output)

    # 生成 Mermaid 图
    mermaid_code = get_mermaid_code()
    st.markdown("#### Mermaid 流程图")
    st.code(mermaid_code, language="mermaid")


def save_reports(result, mermaid_code):
    """保存报告文件"""
    # 保存 HTML 报告
    html_path = "travel_report.html"
    generate_html_report(mermaid_code, result, html_path)
    return html_path


def search_transportation_options(origin, destination, budget, preferences):
    """搜索交通方案（不自动选择）"""
    from travel_planner.nodes.transportation import search_transportation
    from travel_planner.states import TransportationState

    state: TransportationState = {
        "origin": origin,
        "destination": destination,
        "budget": budget * 0.2,
        "preferred_transport": [p.strip() for p in preferences.split(",")],
        "transportation_options": [],
        "selected_transportation": None,
        "messages": [],
        "interactive_mode": False,
    }

    result = search_transportation(state)
    return result.get("transportation_options", [])


def search_accommodation_options(location, budget, room_type, check_in, check_out):
    """搜索住宿方案（不自动选择）"""
    from travel_planner.nodes.accommodation import search_accommodation
    from travel_planner.states import AccommodationState
    from datetime import datetime

    # 计算每晚预算
    try:
        check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
        check_out_date = datetime.strptime(check_out, "%Y-%m-%d")
        nights = (check_out_date - check_in_date).days
        if nights <= 0:
            nights = 1
    except ValueError:
        nights = 1

    budget_per_night = (budget * 0.3) / nights  # 住宿占总预算30%

    state: AccommodationState = {
        "location": location,
        "check_in_date": check_in,
        "check_out_date": check_out,
        "budget_per_night": budget_per_night,
        "room_type": room_type,
        "accommodation_options": [],
        "selected_accommodation": None,
        "messages": [],
        "interactive_mode": False,
    }

    try:
        result = search_accommodation(state)
        options = result.get("accommodation_options", [])

        # 如果仍然没有结果，返回默认模拟数据
        if not options:
            print(f"⚠️ 搜索返回空列表，使用默认数据")
            options = [
                {
                    "name": f"{location}书香府邸酒店",
                    "type": "四星级酒店",
                    "room_type": room_type,
                    "price_per_night": int(budget_per_night * 0.8),
                    "rating": 4.8,
                    "location": "市中心景区旁",
                    "amenities": ["WiFi", "早餐", "停车场"],
                    "info": "评分高，位置好"
                },
                {
                    "name": f"{location}商务酒店",
                    "type": "三星级酒店",
                    "room_type": room_type,
                    "price_per_night": int(budget_per_night * 0.5),
                    "rating": 4.3,
                    "location": "商业区",
                    "amenities": ["WiFi", "空调"],
                    "info": "性价比高"
                },
            ]

        return options
    except Exception as e:
        print(f"❌ 住宿搜索失败: {e}")
        import traceback
        traceback.print_exc()
        return []


def generate_attractions(location, interests, days):
    """生成景点推荐"""
    from travel_planner.nodes.attractions import search_attractions, create_itinerary
    from travel_planner.states import AttractionState

    search_state: AttractionState = {
        "location": location,
        "interests": [i.strip() for i in interests.split(",")],
        "visit_duration": days,
        "must_visit": [],
        "attraction_recommendations": [],
        "itinerary": None,
        "messages": [],
        "interactive_mode": False,
    }

    search_result = search_attractions(search_state)
    search_state["attraction_recommendations"] = search_result.get(
        "attraction_recommendations", [])

    itinerary_result = create_itinerary(search_state)
    return itinerary_result.get("itinerary"), search_state["attraction_recommendations"]


def display_step_indicator():
    """显示步骤指示器"""
    step = st.session_state.step
    steps = ["📝 输入信息", "🚗 交通选择", "🏨 住宿选择", "🎯 景点推荐", "✅ 完成"]
    current_idx = {
        "input": 0,
        "transport": 1,
        "accommodation": 2,
        "attractions": 3,
        "result": 4
    }.get(step, 0)

    # 步骤进度条
    progress = (current_idx + 1) / len(steps)
    st.progress(progress)

    # 步骤标签
    cols = st.columns(len(steps))
    for i, (col, label) in enumerate(zip(cols, steps)):
        if i < current_idx:
            col.success(label, icon="✅")
        elif i == current_idx:
            col.info(label, icon="👉")
        else:
            col.write(label)


def main():
    """主函数 - 分步交互模式"""
    initialize_session_state()

    # 标题
    st.markdown('<div class="main-header">🌍 AI 旅行规划助手</div>',
                unsafe_allow_html=True)
    st.markdown('<div class="sub-header">基于 LangGraph 工作流的智能旅行规划系统（浏览器交互模式）</div>',
                unsafe_allow_html=True)

    # 显示步骤指示器
    display_step_indicator()

    # 侧边栏 - 重置按钮
    with st.sidebar:
        st.markdown("### 🛠️ 操作")
        if st.button("🔄 重新开始", use_container_width=True):
            st.session_state.step = 'input'
            st.session_state.user_input = {}
            st.session_state.transport_options = []
            st.session_state.selected_transport = None
            st.session_state.accommodation_options = []
            st.session_state.selected_accommodation = None
            st.session_state.attraction_result = None
            st.rerun()

    # ========== 步骤 1: 输入信息 ==========
    if st.session_state.step == 'input':
        st.markdown("### 📝 步骤 1: 填写旅行信息")

        with st.form("travel_input"):
            from datetime import datetime, timedelta
            today = datetime.now().date()

            col1, col2 = st.columns(2)
            with col1:
                origin = st.text_input("出发地", value="北京")
            with col2:
                destination = st.text_input("目的地", value="镇江")

            col3, col4 = st.columns(2)
            with col3:
                days = st.number_input(
                    "旅行天数", min_value=1, max_value=30, value=3, key="days_input")
            with col4:
                budget = st.number_input(
                    "预算（元）", min_value=1000, max_value=100000, value=5000, step=500)

            col5, col6 = st.columns(2)
            with col5:
                check_in = st.date_input("出发日期", value=today, help="入住日期")
            with col6:
                default_check_out = today + timedelta(days=days)
                check_out = st.date_input(
                    "返回日期", value=default_check_out, help=f"离店日期（建议{days}天后）")

            preferences = st.text_input("偏好（逗号分隔）", value="高铁,四星级,自然景观,历史文化")
            room_type = st.selectbox("房型", ["标准间", "大床房", "豪华套房", "青旅床位"])

            submitted = st.form_submit_button(
                "🚀 开始规划", type="primary", use_container_width=True)

            if submitted:
                st.session_state.user_input = {
                    "origin": origin,
                    "destination": destination,
                    "budget": budget,
                    "preferences": preferences,
                    "days": days,
                    "room_type": room_type,
                    "check_in": str(check_in),
                    "check_out": str(check_out),
                }

                # 搜索交通方案
                with st.spinner("🔍 正在搜索交通方案..."):
                    transport_options = search_transportation_options(
                        origin, destination, budget, preferences
                    )
                    st.session_state.transport_options = transport_options

                st.session_state.step = 'transport'
                st.rerun()

    # ========== 步骤 2: 交通选择 ==========
    elif st.session_state.step == 'transport':
        st.markdown("### 🚗 步骤 2: 选择交通方案")

        user_input = st.session_state.user_input
        options = st.session_state.transport_options

        if not options:
            st.warning("⚠️ 未找到交通方案，请返回修改条件")
            if st.button("← 返回修改"):
                st.session_state.step = 'input'
                st.rerun()
        else:
            st.info(f"找到 **{len(options)}** 个交通方案，AI 推荐已标记")

            # 展示方案
            for i, opt in enumerate(options):
                cost = opt.get('cost', '未知')
                cost_str = f"¥{cost}" if isinstance(
                    cost, (int, float)) else "N/A"

                is_selected = st.session_state.selected_transport == opt

                with st.container():
                    if is_selected:
                        st.markdown(
                            '<div style="border: 2px solid #27ae60; border-radius: 8px; padding: 10px; margin-bottom: 8px; background: #f0fff4;">',
                            unsafe_allow_html=True)
                    else:
                        st.markdown(
                            '<div style="border: 1px solid #e0e0e0; border-radius: 8px; padding: 10px; margin-bottom: 8px;">',
                            unsafe_allow_html=True)

                    col1, col2 = st.columns([3, 1])
                    with col1:
                        label = "✅ " if is_selected else ""
                        st.markdown(f"""
                        **{label}{i+1}. {opt.get('type', '未知')} - {opt.get('name', '未知')}**
                        - 时间: {opt.get('departure_time', '未知')} → {opt.get('arrival_time', '未知')}
                        - 费用: {cost_str}
                        """)
                    with col2:
                        if is_selected:
                            st.success("已选", icon="✅")
                        elif st.button(f"选择方案 {i+1}", key=f"transport_{i}", use_container_width=True):
                            st.session_state.selected_transport = opt
                            st.rerun()

                    st.markdown('</div>', unsafe_allow_html=True)

            # 搜索住宿方案（提前搜索）
            if st.session_state.selected_transport:
                if st.button("确认并继续 →", type="primary", use_container_width=True):
                    with st.spinner("🔍 正在搜索住宿方案，请稍候..."):
                        try:
                            print(f"\n{'='*60}")
                            print(f"🔍 开始搜索住宿方案...")
                            print(f"目的地: {user_input['destination']}")
                            print(f"预算: {user_input['budget']}")
                            print(f"房型: {user_input['room_type']}")
                            print(f"入住: {user_input['check_in']}")
                            print(f"离店: {user_input['check_out']}")
                            print(f"{'='*60}\n")

                            accommodation_options = search_accommodation_options(
                                user_input["destination"],
                                user_input["budget"],
                                user_input["room_type"],
                                user_input["check_in"],
                                user_input["check_out"]
                            )

                            print(
                                f"\n✅ 搜索完成，找到 {len(accommodation_options)} 个住宿方案")
                            if accommodation_options:
                                for i, opt in enumerate(accommodation_options):
                                    print(
                                        f"  [{i+1}] {opt.get('name', '未知')} - ¥{opt.get('price_per_night', '?')}/晚")

                            st.session_state.accommodation_options = accommodation_options
                        except Exception as e:
                            print(f"\n❌ 住宿搜索异常: {e}")
                            import traceback
                            traceback.print_exc()
                            st.session_state.accommodation_options = []

                    st.session_state.step = 'accommodation'
                    st.rerun()
            else:
                st.warning("请先选择一个交通方案")

    # ========== 步骤 3: 住宿选择 ==========
    elif st.session_state.step == 'accommodation':
        st.markdown("### 🏨 步骤 3: 选择住宿方案")

        user_input = st.session_state.user_input
        options = st.session_state.accommodation_options

        if not options:
            st.warning("⚠️ 未找到住宿方案")
        else:
            st.info(f"找到 **{len(options)}** 个住宿方案")

            # 计算住宿天数
            from datetime import datetime
            try:
                check_in = datetime.strptime(
                    user_input["check_in"], "%Y-%m-%d")
                check_out = datetime.strptime(
                    user_input["check_out"], "%Y-%m-%d")
                nights = (check_out - check_in).days
            except ValueError:
                nights = user_input["days"]

            # 展示方案
            for i, opt in enumerate(options):
                price = opt.get('price_per_night', '未知')
                price_str = f"¥{price}/晚" if isinstance(
                    price, (int, float)) else "N/A"
                total = price * \
                    nights if isinstance(price, (int, float)) else 'N/A'
                total_str = f"¥{total}" if isinstance(
                    total, (int, float)) else "N/A"

                is_selected = st.session_state.selected_accommodation == opt

                with st.container():
                    if is_selected:
                        st.markdown(
                            '<div style="border: 2px solid #27ae60; border-radius: 8px; padding: 10px; margin-bottom: 8px; background: #f0fff4;">',
                            unsafe_allow_html=True)
                    else:
                        st.markdown(
                            '<div style="border: 1px solid #e0e0e0; border-radius: 8px; padding: 10px; margin-bottom: 8px;">',
                            unsafe_allow_html=True)

                    col1, col2 = st.columns([3, 1])
                    with col1:
                        label = "✅ " if is_selected else ""
                        st.markdown(f"""
                        **{label}{i+1}. {opt.get('name', '未知')}**
                        - 类型: {opt.get('type', '未知')} | 评分: {opt.get('rating', '未知')}
                        - 价格: {price_str} | {nights}晚总计: {total_str}
                        - 位置: {opt.get('location', '未知')}
                        """)
                    with col2:
                        if is_selected:
                            st.success("已选", icon="✅")
                        elif st.button(f"选择方案 {i+1}", key=f"accommodation_{i}", use_container_width=True):
                            opt["nights"] = nights
                            opt["total_cost"] = total if isinstance(
                                total, (int, float)) else 0
                            st.session_state.selected_accommodation = opt
                            st.rerun()

                    st.markdown('</div>', unsafe_allow_html=True)

            if st.button("确认并继续 →", type="primary", use_container_width=True):
                if st.session_state.selected_accommodation:
                    # 生成景点推荐
                    with st.spinner("🔍 正在生成景点推荐..."):
                        try:
                            print(f"\n🎯 开始生成景点推荐...")
                            print(f"   目的地: {user_input['destination']}")
                            print(f"   偏好: {user_input['preferences']}")
                            print(f"   天数: {user_input['days']}")

                            itinerary, attractions = generate_attractions(
                                user_input["destination"],
                                user_input["preferences"],
                                user_input["days"]
                            )

                            print(
                                f"✅ 景点生成完成: {len(attractions) if attractions else 0} 个景点")

                            st.session_state.attraction_result = {
                                "itinerary": itinerary,
                                "attractions": attractions
                            }
                        except Exception as e:
                            print(f"❌ 景点生成失败: {e}")
                            import traceback
                            traceback.print_exc()
                            st.error(f"景点生成失败: {e}")
                            st.rerun()
                    st.session_state.step = 'attractions'
                    st.rerun()
                else:
                    st.warning("请先选择一个住宿方案")

    # ========== 步骤 4: 景点推荐 ==========
    elif st.session_state.step == 'attractions':
        st.markdown("### 🎯 步骤 4: 查看景点推荐")

        attraction_result = st.session_state.attraction_result
        if attraction_result:
            itinerary = attraction_result.get("itinerary")
            attractions = attraction_result.get("attractions", [])

            if attractions:
                st.success(f"推荐 **{len(attractions)}** 个景点")
                for i, attr in enumerate(attractions):
                    cost = attr.get('cost', '未知')
                    cost_str = f"¥{cost}" if isinstance(
                        cost, (int, float)) else "N/A"
                    st.info(f"""
                    **{i+1}. {attr.get('name', '未知')}**
                    - 类型: {attr.get('type', '未知')}
                    - 门票: {cost_str}
                    - 推荐时长: {attr.get('duration', '未知')}
                    """)

            if st.button("生成最终计划 →", type="primary", use_container_width=True):
                st.session_state.step = 'result'
                st.rerun()

    # ========== 步骤 5: 结果展示 ==========
    elif st.session_state.step == 'result':
        st.markdown("### ✅ 旅行规划完成！")

        user_input = st.session_state.user_input
        selected_transport = st.session_state.selected_transport
        selected_accommodation = st.session_state.selected_accommodation
        attraction_result = st.session_state.attraction_result

        # 计算总费用
        total_cost = 0
        if selected_transport:
            cost = selected_transport.get('cost', 0)
            if isinstance(cost, (int, float)):
                total_cost += cost
        if selected_accommodation:
            total_cost += selected_accommodation.get('total_cost', 0)
        if attraction_result:
            itinerary = attraction_result.get("itinerary", {})
            total_cost += itinerary.get("total_cost", 0)

        # 展示结果
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("### 🚗 交通方案")
            if selected_transport:
                st.success(f"""
                **{selected_transport.get('name', 'N/A')}**
                - 类型: {selected_transport.get('type', 'N/A')}
                - 时间: {selected_transport.get('departure_time', 'N/A')} → {selected_transport.get('arrival_time', 'N/A')}
                - 费用: ¥{selected_transport.get('cost', 'N/A')}
                """)

        with col2:
            st.markdown("### 🏨 住宿方案")
            if selected_accommodation:
                st.success(f"""
                **{selected_accommodation.get('name', 'N/A')}**
                - 类型: {selected_accommodation.get('type', 'N/A')}
                - 价格: ¥{selected_accommodation.get('price_per_night', 'N/A')}/晚
                - 入住: {selected_accommodation.get('nights', 'N/A')} 晚
                - 总费用: ¥{selected_accommodation.get('total_cost', 'N/A')}
                """)

        with col3:
            st.markdown("### 🎯 景点推荐")
            if attraction_result:
                attractions = attraction_result.get("attractions", [])
                for i, attr in enumerate(attractions[:3], 1):
                    st.success(
                        f"{i}. {attr.get('name', 'N/A')} - ¥{attr.get('cost', 'N/A')}")

        # 费用统计
        st.markdown("---")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("💰 总费用", f"¥{total_cost:.2f}")
        with col2:
            st.metric("💳 预算", f"¥{user_input['budget']:.2f}")
        with col3:
            remaining = user_input['budget'] - total_cost
            st.metric("💵 剩余", f"¥{remaining:.2f}")

        # 操作按钮
        st.markdown("---")

        # 先构建报告内容（无论是否点击按钮都准备，以便下载按钮可用）
        report_result = {
            "origin": user_input['origin'],
            "destination": user_input['destination'],
            "start_date": user_input['check_in'],
            "end_date": user_input['check_out'],
            "total_budget": user_input['budget'],
            "final_plan": {
                "trip_overview": {
                    "origin": user_input['origin'],
                    "destination": user_input['destination'],
                    "start_date": user_input['check_in'],
                    "end_date": user_input['check_out'],
                    "total_budget": user_input['budget'],
                },
                "transportation": selected_transport,
                "accommodation": selected_accommodation,
                "attractions": attraction_result,
                "total_estimated_cost": total_cost
            },
            "budget": user_input['budget']
        }
        mermaid_code = get_mermaid_code()
        report_html = generate_html_report(mermaid_code, report_result, "travel_report.html")

        col1, col2 = st.columns(2)
        with col1:
            st.success("✅ 旅行规划完成！")
            # 读取生成的 HTML 内容供下载
            with open(report_html, "r", encoding="utf-8") as f:
                html_content = f.read()
            st.download_button(
                label="💾 下载 HTML 报告",
                data=html_content,
                file_name="travel_report.html",
                mime="text/html",
                use_container_width=True,
            )

        with col2:
            if st.button("🔄 重新规划", use_container_width=True):
                st.session_state.step = 'input'
                st.session_state.user_input = {}
                st.session_state.transport_options = []
                st.session_state.selected_transport = None
                st.session_state.accommodation_options = []
                st.session_state.selected_accommodation = None
                st.session_state.attraction_result = None
                st.rerun()

        st.markdown("---")

        # 运行按钮（已废弃：分步交互模式已取代此入口）

    # 主区域
    if st.session_state.workflow_result:
        # 显示结果
        display_result(st.session_state.workflow_result)

        # 可视化
        display_workflow_visualization()

        # 保存报告
        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 保存 HTML 报告", use_container_width=True):
                mermaid_code = get_mermaid_code()
                html_path = save_reports(
                    st.session_state.workflow_result, mermaid_code)
                st.success(f"✅ 报告已保存至: {html_path}")

        with col2:
            if st.button("📋 复制 Mermaid 代码", use_container_width=True):
                mermaid_code = get_mermaid_code()
                st.code(mermaid_code, language="mermaid")
    else:
        # 欢迎页面
        st.markdown("""
        ### 👋 欢迎使用 AI 旅行规划助手！
        
        请在左侧填写您的旅行信息，然后点击"开始规划"按钮。
        
        **功能特点**：
        - 🚄 智能交通规划：推荐最优高铁/航班方案
        - 🏨 精选住宿推荐：根据预算和偏好推荐酒店
        - 🎯 景点智能推荐：匹配您的兴趣爱好
        - 💰 预算智能控制：合理规划各项支出
        - 📊 工作流可视化：透明展示规划过程
        
        **技术架构**：
        - LangGraph 1.0+ 工作流编排
        - DashScope（通义千问）大模型
        - Tavily 联网搜索
        - Streamlit Web 界面
        """)

        # 显示工作流结构
        st.markdown("---")
        st.markdown("### 📊 工作流架构预览")
        import io
        import sys
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        print_ascii_graph()
        ascii_output = sys.stdout.getvalue()
        sys.stdout = old_stdout
        st.text(ascii_output)


if __name__ == "__main__":
    main()
