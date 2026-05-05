"""
LangGraph 旅行规划工作流 - 主程序入口
"""
import os
from dotenv import load_dotenv

from states import TravelPlanningState
from graph import get_compiled_graph, get_mermaid_diagram
from visualize import visualize_workflow, save_mermaid_file, generate_html_report, print_ascii_graph, get_mermaid_code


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
        print(f"   费用: ¥{transportation.get('cost', 0):.2f}")

    # 住宿方案
    accommodation = plan.get("accommodation")
    if accommodation:
        print("\n🏨 住宿方案:")
        print(f"   酒店: {accommodation.get('name', 'N/A')}")
        print(f"   类型: {accommodation.get('type', 'N/A')}")
        print(f"   房型: {accommodation.get('room_type', 'N/A')}")
        print(f"   入住天数: {accommodation.get('nights', 0)} 晚")
        print(f"   每晚价格: ¥{accommodation.get('price_per_night', 0):.2f}")
        print(f"   总费用: ¥{accommodation.get('total_cost', 0):.2f}")
        print(f"   评分: ⭐ {accommodation.get('rating', 0):.1f}")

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
    origin = input("请输入出发地 (默认: 北京): ").strip() or "北京"
    destination = input("请输入目的地 (默认: 上海): ").strip() or "上海"
    start_date = input("请输入出发日期 (默认: 2025-05-10): ").strip() or "2025-05-10"
    end_date = input("请输入返回日期 (默认: 2025-05-15): ").strip() or "2025-05-15"

    budget_input = input("请输入总预算 (默认: 10000): ").strip()
    total_budget = float(budget_input) if budget_input else 10000.0

    interests_input = input("请输入兴趣爱好 (用逗号分隔, 默认: 文化,美食,购物): ").strip()
    interests = [i.strip() for i in interests_input.split(
        ",")] if interests_input else ["文化", "美食", "购物"]

    transport_input = input("请输入偏好的交通方式 (用逗号分隔, 默认: 飞机,高铁): ").strip()
    preferred_transport = [t.strip() for t in transport_input.split(
        ",")] if transport_input else ["飞机", "高铁"]

    room_type = input("请输入房型 (默认: 标准间): ").strip() or "标准间"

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
        "final_plan": None,
        "messages": [],
        "current_step": "",
    }

    return initial_state


def run_demo_mode():
    """演示运行模式"""
    print_separator("LangGraph 旅行规划演示模式")

    # 演示用的初始状态
    initial_state: TravelPlanningState = {
        "user_request": "从上海到镇江的旅行",
        "origin": "上海",
        "destination": "镇江",
        "start_date": "2025-05-10",
        "end_date": "2025-05-15",
        "total_budget": 2000.0,
        "interests": ["文化", "美食", "购物"],
        "preferred_transport": ["飞机", "高铁"],
        "room_type": "标准间",
        "needs_transportation": True,
        "needs_accommodation": True,
        "needs_attractions": True,
        "transportation_result": None,
        "accommodation_result": None,
        "attraction_result": None,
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

    # 编译并运行工作流
    graph = get_compiled_graph()

    # 流式执行，打印每个节点的输出
    print("📊 工作流执行过程:\n")

    for event in graph.stream(initial_state):
        for node_name, node_output in event.items():
            print(f"\n📍 节点 [{node_name}] 执行完成")
            if "messages" in node_output:
                for msg in node_output.get("messages", []):
                    if msg:
                        print(f"   {msg}")

    # 获取最终状态
    final_state = graph.invoke(initial_state)

    # 打印旅行计划摘要
    print_plan_summary(final_state)

    # 工作流可视化输出
    print_separator("工作流可视化")
    print_ascii_graph()

    # 可视化输出选项
    viz_choice = input(
        "\n是否保存可视化文件? (1) Mermaid 文件 (2) PNG 图片 (3) HTML 报告 (4) 全部保存 (其他) 不保存: ").strip()

    if viz_choice == "1":
        save_mermaid_file("travel_workflow.mmd")
    elif viz_choice == "2":
        from visualize import generate_png_image
        generate_png_image("travel_workflow.png")
    elif viz_choice == "3":
        mermaid = get_mermaid_code()
        result = {
            "origin": final_state.get("origin"),
            "destination": final_state.get("destination"),
            "start_date": final_state.get("start_date"),
            "end_date": final_state.get("end_date"),
            "total_cost": final_state.get("final_plan", {}).get("total_estimated_cost", 0),
        }
        generate_html_report(mermaid, result, "travel_report.html")
    elif viz_choice == "4":
        save_mermaid_file("travel_workflow.mmd")
        from visualize import generate_png_image
        generate_png_image("travel_workflow.png")
        mermaid = get_mermaid_code()
        result = {
            "origin": final_state.get("origin"),
            "destination": final_state.get("destination"),
            "start_date": final_state.get("start_date"),
            "end_date": final_state.get("end_date"),
            "total_cost": final_state.get("final_plan", {}).get("total_estimated_cost", 0),
        }
        generate_html_report(mermaid, result, "travel_report.html")

    return final_state


if __name__ == "__main__":
    main()
