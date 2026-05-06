"""
LangGraph 旅行规划工作流 - 主程序入口
"""
import sys
import io
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import os
from dotenv import load_dotenv

from travel_planner.states import TravelPlanningState
from travel_planner.graphs.main import get_compiled_graph, get_compiled_two_phase_graph, get_mermaid_diagram
from travel_planner.utils.visualize import visualize_workflow, save_mermaid_file, generate_html_report, print_ascii_graph, get_mermaid_code
from travel_planner.config import (
    DEFAULT_ORIGIN, DEFAULT_DESTINATION, DEFAULT_START_DATE, DEFAULT_END_DATE,
    DEFAULT_TOTAL_BUDGET, DEFAULT_INTERESTS, DEFAULT_PREFERRED_TRANSPORT, DEFAULT_ROOM_TYPE,
    DEMO_ORIGIN, DEMO_DESTINATION, DEMO_BUDGET,
)


def print_separator(title: str = ""):
    """打印分隔线"""
    if title:
        print(f"\n{'='*20} {title} {'='*20}\n")
    else:
        print(f"\n{'='*50}\n")


def print_plan_summary(state: TravelPlanningState):
    """打印旅行计划摘要"""
    plan = state.get("final_plan", {})

    print_separator("旅行计划摘要")

    # 行程概览
    overview = plan.get("trip_overview", {})
    print("📍 行程概览:")
    print(f"   出发地: {overview.get('origin', 'N/A')}")
    print(f"   目的地: {overview.get('destination', 'N/A')}")
    print(f"   出发日期: {overview.get('start_date', 'N/A')}")
    print(f"   返回日期: {overview.get('end_date', 'N/A')}")
    print(f"   总预算: ¥{overview.get('total_budget', 0):.2f}")

    # 交通方案
    transportation = plan.get("transportation")
    if transportation:
        print("\n🚗 交通方案:")
        print(f"   类型: {transportation.get('type', 'N/A')}")
        print(f"   班次: {transportation.get('name', 'N/A')}")
        print(f"   出发时间: {transportation.get('departure_time', 'N/A')}")
        print(f"   到达时间: {transportation.get('arrival_time', 'N/A')}")
        cost = transportation.get('cost')
        print(f"   费用: ¥{cost if isinstance(cost, (int, float)) else 'N/A'}")

    # 住宿方案
    accommodation = plan.get("accommodation")
    if accommodation:
        print("\n🏨 住宿方案:")
        print(f"   酒店: {accommodation.get('name', 'N/A')}")
        print(f"   类型: {accommodation.get('type', 'N/A')}")
        print(f"   房型: {accommodation.get('room_type', 'N/A')}")
        print(f"   入住天数: {accommodation.get('nights', 0)} 晚")
        price = accommodation.get('price_per_night')
        print(
            f"   每晚价格: ¥{price if isinstance(price, (int, float)) else 'N/A'}")
        total = accommodation.get('total_cost')
        print(
            f"   总费用: ¥{total if isinstance(total, (int, float)) else 'N/A'}")
        rating = accommodation.get('rating')
        print(
            f"   评分: ⭐ {rating if isinstance(rating, (int, float)) else 'N/A'}")

    # 景点行程
    attractions = plan.get("attractions")
    if attractions and attractions.get("itinerary"):
        print("\n🎯 行程安排:")
        itinerary = attractions["itinerary"]
        for day_plan in itinerary.get("days", []):
            day = day_plan.get("day", 0)
            print(f"\n   第 {day} 天:")
            for attr in day_plan.get("attractions", []):
                print(
                    f"   - {attr.get('name', 'N/A')} ({attr.get('type', 'N/A')})")
                print(
                    f"     时长: {attr.get('duration', 'N/A')}, 费用: ¥{attr.get('cost', 0)}")

    # 总费用
    total_cost = plan.get("total_estimated_cost", 0)
    print(f"\n💰 预估总费用: ¥{total_cost:.2f}")

    print_separator()


def run_interactive_mode():
    """交互式运行模式"""
    print_separator("LangGraph 旅行规划助手")
    print("欢迎使用旅行规划助手！请提供您的旅行需求。\n")

    # 收集用户输入
    origin = input(f"请输入出发地 (默认: {DEFAULT_ORIGIN}): ").strip() or DEFAULT_ORIGIN
    destination = input(f"请输入目的地 (默认: {DEFAULT_DESTINATION}): ").strip() or DEFAULT_DESTINATION
    start_date = input(f"请输入出发日期 (默认: {DEFAULT_START_DATE}): ").strip() or DEFAULT_START_DATE
    end_date = input(f"请输入返回日期 (默认: {DEFAULT_END_DATE}): ").strip() or DEFAULT_END_DATE

    budget_input = input(f"请输入总预算 (默认: {DEFAULT_TOTAL_BUDGET:.0f}): ").strip()
    total_budget = float(budget_input) if budget_input else DEFAULT_TOTAL_BUDGET

    interests_input = input(f"请输入兴趣爱好 (用逗号分隔, 默认: {','.join(DEFAULT_INTERESTS)}): ").strip()
    interests = [i.strip() for i in interests_input.split(
        ",")] if interests_input else DEFAULT_INTERESTS

    transport_input = input(f"请输入偏好的交通方式 (用逗号分隔, 默认: {','.join(DEFAULT_PREFERRED_TRANSPORT)}): ").strip()
    preferred_transport = [t.strip() for t in transport_input.split(
        ",")] if transport_input else DEFAULT_PREFERRED_TRANSPORT

    room_type = input(f"请输入房型 (默认: {DEFAULT_ROOM_TYPE}): ").strip() or DEFAULT_ROOM_TYPE

    # 构建初始状态
    initial_state: TravelPlanningState = {
        "user_request": f"从{origin}到{destination}的旅行",
        "origin": origin,
        "destination": destination,
        "start_date": start_date,
        "end_date": end_date,
        "total_budget": total_budget,
        "interests": interests,
        "preferred_transport": preferred_transport,
        "room_type": room_type,
        "needs_transportation": True,
        "needs_accommodation": True,
        "needs_attractions": True,
        "transportation_result": None,
        "accommodation_result": None,
        "attraction_result": None,
        "transportation_search_result": None,
        "accommodation_search_result": None,
        "attraction_search_result": None,
        "transport_budget": None,
        "hotel_budget_per_night": None,
        "attraction_budget": None,
        "final_plan": None,
        "messages": [],
        "current_step": "",
        "interactive_mode": True,  # 启用交互模式
    }

    return initial_state


def run_demo_mode():
    """演示运行模式"""
    print_separator("LangGraph 旅行规划演示模式")

    # 演示用的初始状态
    initial_state: TravelPlanningState = {
        "user_request": f"从{DEMO_ORIGIN}到{DEMO_DESTINATION}的旅行",
        "origin": DEMO_ORIGIN,
        "destination": DEMO_DESTINATION,
        "start_date": DEFAULT_START_DATE,
        "end_date": DEFAULT_END_DATE,
        "total_budget": DEMO_BUDGET,
        "interests": DEFAULT_INTERESTS,
        "preferred_transport": DEFAULT_PREFERRED_TRANSPORT,
        "room_type": DEFAULT_ROOM_TYPE,
        "needs_transportation": True,
        "needs_accommodation": True,
        "needs_attractions": True,
        "transportation_result": None,
        "accommodation_result": None,
        "attraction_result": None,
        "transportation_search_result": None,
        "accommodation_search_result": None,
        "attraction_search_result": None,
        "transport_budget": None,
        "hotel_budget_per_night": None,
        "attraction_budget": None,
        "final_plan": None,
        "messages": [],
        "current_step": "",
    }

    print("📋 演示场景:")
    print(f"   出发地: {initial_state['origin']}")
    print(f"   目的地: {initial_state['destination']}")
    print(
        f"   日期: {initial_state['start_date']} 至 {initial_state['end_date']}")
    print(f"   预算: ¥{initial_state['total_budget']:.2f}")
    print(f"   兴趣: {', '.join(initial_state['interests'])}")

    return initial_state


def main():
    """主函数"""
    # 加载环境变量
    load_dotenv()

    print("\n🚀 启动旅行规划工作流...")

    # 选择运行模式
    mode = input("\n请选择运行模式: (1) 演示模式 (2) 交互模式 [默认: 1]: ").strip()

    if mode == "2":
        initial_state = run_interactive_mode()
    else:
        initial_state = run_demo_mode()

    print_separator("开始规划")

    # 使用两阶段工作流：并行搜索 + 串行选择
    graph = get_compiled_two_phase_graph()

    # 流式执行，打印每个节点的输出
    print("📊 工作流执行过程:\n")

    final_state = initial_state
    printed_count = 0
    for event in graph.stream(initial_state, stream_mode="values"):
        final_state = event
        messages = final_state.get("messages", [])
        for msg in messages[printed_count:]:
            if msg:
                print(f"   {msg}")
        printed_count = len(messages)

    # 打印旅行计划摘要
    print_plan_summary(final_state)

    # 工作流可视化输出
    print_separator("工作流可视化")
    print_ascii_graph()

    # 可视化输出选项
    try:
        viz_choice = input(
            "\n是否保存可视化文件? (1) Mermaid 文件 (2) PNG 图片 (3) HTML 报告 (4) 全部保存 (其他) 不保存: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n⚠️ 跳过可视化保存（非交互模式）")
        viz_choice = ""

    if viz_choice == "1":
        save_mermaid_file("travel_workflow.mmd")
    elif viz_choice == "2":
        from travel_planner.utils.visualize import generate_png_image
        generate_png_image("travel_workflow.png")
    elif viz_choice == "3":
        mermaid = get_mermaid_code()
        generate_html_report(mermaid, final_state, "travel_report.html")
    elif viz_choice == "4":
        save_mermaid_file("travel_workflow.mmd")
        from travel_planner.utils.visualize import generate_png_image
        generate_png_image("travel_workflow.png")
        mermaid = get_mermaid_code()
        generate_html_report(mermaid, final_state, "travel_report.html")

    return final_state


if __name__ == "__main__":
    main()
