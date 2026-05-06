"""
LangGraph 旅行规划工作流 - 可视化模块
支持 Mermaid 图、PNG 图片、ASCII 图等多种输出格式
"""
import os
from typing import Optional

from travel_planner.graphs.main import get_compiled_graph, create_travel_planning_graph


def get_mermaid_code() -> str:
    """获取工作流的 Mermaid 图代码"""
    graph = get_compiled_graph()
    try:
        # LangGraph 1.0+ 支持 draw_mermaid
        mermaid_code = graph.get_graph().draw_mermaid()
        return mermaid_code
    except Exception as e:
        print(f"[可视化] 无法生成 Mermaid 图: {e}")
        return get_fallback_mermaid()


def get_fallback_mermaid() -> str:
    """备用 Mermaid 图代码（当 LangGraph 无法生成时使用）"""
    return """
graph TB
    START([开始])
    parse_user_request[解析用户请求]
    analyze_requirements[分析规划需求]
    
    subgraph transportation_branch[交通规划子图]
        direction TB
        search_trans[搜索交通方案]
        select_trans[选择交通方案]
    end
    
    subgraph accommodation_branch[住宿规划子图]
        direction TB
        search_acc[搜索住宿方案]
        select_acc[选择住宿方案]
    end
    
    subgraph attraction_branch[景点规划子图]
        direction TB
        search_attr[搜索景点]
        create_itinerary[创建行程]
    end
    
    merge_results[合并规划结果]
    END([结束])
    
    START --> parse_user_request
    parse_user_request --> analyze_requirements
    
    analyze_requirements -->|需要交通| search_trans
    analyze_requirements -->|需要住宿| search_acc
    analyze_requirements -->|需要景点| search_attr
    
    search_trans --> select_trans
    select_trans --> merge_results
    
    search_acc --> select_acc
    select_acc --> merge_results
    
    search_attr --> create_itinerary
    create_itinerary --> merge_results
    
    merge_results --> END
"""


def save_mermaid_file(output_path: str = "workflow.mmd") -> str:
    """保存 Mermaid 图到文件"""
    mermaid_code = get_mermaid_code()
    full_path = os.path.abspath(output_path)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(mermaid_code)
    print(f"✅ Mermaid 图已保存到: {full_path}")
    return full_path


def generate_png_image(output_path: str = "workflow.png") -> Optional[str]:
    """
    生成 PNG 图片（需要安装 graphviz 和相关依赖）
    """
    try:
        graph = get_compiled_graph()
        # 尝试使用 draw_mermaid_png
        png_data = graph.get_graph().draw_mermaid_png()
        full_path = os.path.abspath(output_path)
        with open(full_path, "wb") as f:
            f.write(png_data)
        print(f"✅ PNG 图片已保存到: {full_path}")
        return full_path
    except ImportError:
        print("⚠️ 未安装必要依赖，无法生成 PNG 图片")
        print("   安装方法: pip install graphviz pygraphviz")
        return None
    except Exception as e:
        print(f"⚠️ PNG 图片生成失败: {e}")
        return None


def print_ascii_graph():
    """打印 ASCII 格式的流程图（适用于终端显示）"""
    ascii_graph = """
╔══════════════════════════════════════════════════════════════════╗
║              LangGraph 旅行规划工作流结构图                        ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                   ║
║    [START] ──────────────────────────────────────────────────>   ║
║       │                                                           ║
║       ▼                                                           ║
║  ┌─────────────────┐                                              ║
║  │ 解析用户请求     │                                              ║
║  │ (parse_user)    │                                              ║
║  └─────────────────┘                                              ║
║       │                                                           ║
║       ▼                                                           ║
║  ┌─────────────────┐                                              ║
║  │ 分析规划需求     │                                              ║
║  │ (analyze)       │                                              ║
║  └─────────────────┘                                              ║
║       │                                                           ║
║       ├────────────────────┬────────────────────┐                ║
║       │                    │                    │                ║
║       ▼                    ▼                    ▼                ║
║  ┌──────────┐        ┌──────────┐        ┌──────────┐            ║
║  │ 交通规划  │        │ 住宿规划  │        │ 景点规划  │            ║
║  │ (subgraph)│        │ (subgraph)│        │ (subgraph)│            ║
║  │          │        │          │        │          │            ║
║  │ 搜索方案  │        │ 搜索方案  │        │ 搜索景点  │            ║
║  │ 选择方案  │        │ 选择方案  │        │ 创建行程  │            ║
║  └──────────┘        └──────────┘        └──────────┘            ║
║       │                    │                    │                ║
║       └────────────────────┴────────────────────┘                ║
║                          │                                        ║
║                          ▼                                        ║
║                 ┌─────────────────┐                               ║
║                 │ 合并规划结果     │                               ║
║                 │ (merge_results) │                               ║
║                 └─────────────────┘                               ║
║                          │                                        ║
║                          ▼                                        ║
║                     [END]                                          ║
║                                                                   ║
╚══════════════════════════════════════════════════════════════════╝
"""
    print(ascii_graph)


def print_execution_trace(events: list):
    """
    打印执行轨迹的可视化输出

    Args:
        events: graph.stream() 返回的事件列表
    """
    print("\n" + "─" * 60)
    print("📊 工作流执行轨迹")
    print("─" * 60)

    node_colors = {
        "parse_user_request": "🔵",
        "analyze_requirements": "🟡",
        "transportation_planning": "🚗",
        "accommodation_planning": "🏨",
        "attraction_planning": "🎯",
        "merge_results": "✅",
    }

    for i, event in enumerate(events, 1):
        for node_name, node_output in event.items():
            icon = node_colors.get(node_name, "📌")
            print(f"\n{icon} 步骤 {i}: [{node_name}]")
            if "messages" in node_output:
                for msg in node_output.get("messages", []):
                    if msg:
                        print(f"   │ {msg}")

    print("\n" + "─" * 60)


def visualize_workflow(
    output_format: str = "mermaid",
    output_path: Optional[str] = None,
    show_ascii: bool = True
):
    """
    综合可视化输出

    Args:
        output_format: 输出格式 ("mermaid", "png", "both")
        output_path: 输出文件路径
        show_ascii: 是否显示 ASCII 图
    """
    print("\n" + "=" * 50)
    print("📐 工作流可视化")
    print("=" * 50 + "\n")

    if show_ascii:
        print_ascii_graph()

    if output_format in ("mermaid", "both"):
        if output_path:
            save_mermaid_file(output_path if output_format ==
                              "mermaid" else "workflow.mmd")
        else:
            print("\n📝 Mermaid 代码:")
            print("-" * 40)
            print(get_mermaid_code())
            print("-" * 40)

    if output_format in ("png", "both"):
        png_path = output_path if output_format == "png" else "workflow.png"
        generate_png_image(png_path)


# ==================== HTML 可视化 ====================

def generate_html_report(
    mermaid_code: str,
    execution_result: dict,
    output_path: str = "workflow_report.html"
) -> str:
    """
    生成包含可视化图和执行结果的 HTML 报告
    """

    # 提取规划详情
    final_plan = execution_result.get("final_plan", {})
    transportation = final_plan.get("transportation", {})
    accommodation = final_plan.get("accommodation", {})
    attractions = final_plan.get("attractions", {})
    trip_overview = final_plan.get("trip_overview", {})

    # 交通信息
    transport_html = ""
    if transportation:
        cost = transportation.get('cost')
        cost_str = f"¥{cost}" if isinstance(cost, (int, float)) else "N/A"
        transport_html = f"""
        <div class="result-card transport-card">
            <h3>🚗 交通方案</h3>
            <p><strong>类型:</strong> {transportation.get('type', 'N/A')}</p>
            <p><strong>班次:</strong> {transportation.get('name', 'N/A')}</p>
            <p><strong>出发时间:</strong> {transportation.get('departure_time', 'N/A')}</p>
            <p><strong>到达时间:</strong> {transportation.get('arrival_time', 'N/A')}</p>
            <p><strong>费用:</strong> {cost_str}</p>
            {f'<p><strong>AI 推荐理由:</strong> {transportation.get("ai_reason", "")}</p>' if transportation.get('ai_reason') else ''}
        </div>
        """

    # 住宿信息
    accommodation_html = ""
    if accommodation:
        price = accommodation.get('price_per_night')
        price_str = f"¥{price}" if isinstance(price, (int, float)) else "N/A"
        total = accommodation.get('total_cost')
        total_str = f"¥{total}" if isinstance(total, (int, float)) else "N/A"
        rating = accommodation.get('rating')
        rating_str = f"⭐ {rating}" if isinstance(
            rating, (int, float)) else "N/A"
        accommodation_html = f"""
        <div class="result-card accommodation-card">
            <h3>🏨 住宿方案</h3>
            <p><strong>酒店:</strong> {accommodation.get('name', 'N/A')}</p>
            <p><strong>类型:</strong> {accommodation.get('type', 'N/A')}</p>
            <p><strong>房型:</strong> {accommodation.get('room_type', 'N/A')}</p>
            <p><strong>入住天数:</strong> {accommodation.get('nights', 0)} 晚</p>
            <p><strong>每晚价格:</strong> {price_str}</p>
            <p><strong>总费用:</strong> {total_str}</p>
            <p><strong>评分:</strong> {rating_str}</p>
            {f'<p><strong>AI 推荐理由:</strong> {accommodation.get("ai_reason", "")}</p>' if accommodation.get('ai_reason') else ''}
        </div>
        """

    # 景点行程信息
    itinerary_html = ""
    if attractions and attractions.get("itinerary"):
        itinerary = attractions.get("itinerary", {})
        days = itinerary.get("days", [])
        ai_reason = itinerary.get("ai_reason", "")

        days_html = ""
        for day in days:
            day_num = day.get("day", 1)
            day_attractions = day.get("attractions", [])
            day_items = ""
            for attr in day_attractions:
                attr_cost = attr.get('cost')
                attr_cost_str = f"¥{attr_cost}" if isinstance(
                    attr_cost, (int, float)) else "免费"
                day_items += f"""
                <div class="attraction-item">
                    <span class="attr-name">{attr.get('name', 'N/A')}</span>
                    <span class="attr-type">{attr.get('type', 'N/A')}</span>
                    <span class="attr-cost">{attr_cost_str}</span>
                </div>
                """
            days_html += f"""
            <div class="day-schedule">
                <h4>第 {day_num} 天</h4>
                {day_items}
            </div>
            """

        itinerary_html = f"""
        <div class="result-card attraction-card">
            <h3>🎯 行程安排</h3>
            {f'<p><strong>AI 安排理由:</strong> {ai_reason}</p>' if ai_reason else ''}
            {days_html}
        </div>
        """

    # 总费用
    total_cost = final_plan.get("total_estimated_cost", 0)

    html_template = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LangGraph 旅行规划工作流报告</title>
    <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
    <style>
        body {{
            font-family: 'Microsoft YaHei', sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        }}
        .container {{
            background: white;
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 15px;
            font-size: 2em;
        }}
        h2 {{
            color: #34495e;
            margin-top: 30px;
            font-size: 1.5em;
        }}
        .mermaid {{
            background: #fafafa;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
            border: 1px solid #eee;
        }}
        .overview-section {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            margin: 20px 0;
            display: flex;
            flex-wrap: wrap;
            justify-content: space-around;
        }}
        .overview-item {{
            text-align: center;
            padding: 10px 20px;
        }}
        .overview-item strong {{
            font-size: 0.9em;
            opacity: 0.8;
        }}
        .overview-item span {{
            font-size: 1.2em;
            font-weight: bold;
        }}
        .result-card {{
            background: #fff;
            border-radius: 10px;
            padding: 20px;
            margin: 15px 0;
            border-left: 4px solid;
            box-shadow: 0 3px 10px rgba(0,0,0,0.08);
        }}
        .transport-card {{ border-left-color: #e74c3c; }}
        .accommodation-card {{ border-left-color: #9b59b6; }}
        .attraction-card {{ border-left-color: #27ae60; }}
        .result-card h3 {{
            margin-bottom: 15px;
            color: #2c3e50;
        }}
        .result-card p {{
            margin: 8px 0;
            color: #555;
        }}
        .day-schedule {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            margin: 10px 0;
        }}
        .day-schedule h4 {{
            color: #27ae60;
            margin-bottom: 10px;
        }}
        .attraction-item {{
            display: flex;
            justify-content: space-between;
            padding: 8px 15px;
            background: white;
            border-radius: 5px;
            margin: 5px 0;
        }}
        .attr-name {{ font-weight: bold; color: #2c3e50; }}
        .attr-type {{ color: #7f8c8d; font-size: 0.9em; }}
        .attr-cost {{ color: #e74c3c; }}
        .total-cost {{
            background: linear-gradient(135deg, #f39c12 0%, #e74c3c 100%);
            color: white;
            padding: 25px;
            border-radius: 10px;
            text-align: center;
            margin-top: 30px;
        }}
        .total-cost h3 {{
            font-size: 1.5em;
            margin-bottom: 10px;
        }}
        .total-cost .amount {{
            font-size: 2.5em;
            font-weight: bold;
        }}
        .footer {{
            text-align: center;
            margin-top: 30px;
            padding: 20px;
            color: #7f8c8d;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🧳 LangGraph 旅行规划工作流报告</h1>
        
        <h2>📊 工作流结构图</h2>
        <div class="mermaid">
{mermaid_code}
        </div>
        
        <h2>📍 行程概览</h2>
        <div class="overview-section">
            <div class="overview-item">
                <strong>出发地</strong><br>
                <span>{trip_overview.get('origin', execution_result.get('origin', 'N/A'))}</span>
            </div>
            <div class="overview-item">
                <strong>目的地</strong><br>
                <span>{trip_overview.get('destination', execution_result.get('destination', 'N/A'))}</span>
            </div>
            <div class="overview-item">
                <strong>出发日期</strong><br>
                <span>{trip_overview.get('start_date', execution_result.get('start_date', 'N/A'))}</span>
            </div>
            <div class="overview-item">
                <strong>返回日期</strong><br>
                <span>{trip_overview.get('end_date', execution_result.get('end_date', 'N/A'))}</span>
            </div>
            <div class="overview-item">
                <strong>预算</strong><br>
                <span>¥{trip_overview.get('total_budget', execution_result.get('total_budget', execution_result.get('budget', 0)))}</span>
            </div>
        </div>
        
        <h2>📋 规划详情</h2>
        {transport_html}
        {accommodation_html}
        {itinerary_html}
        
        <div class="total-cost">
            <h3>💰 预估总费用</h3>
            <div class="amount">¥{total_cost:.2f}</div>
        </div>
        
        <div class="footer">
            <p>报告生成时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p>Powered by LangGraph + DashScope + Tavily</p>
        </div>
    </div>
    
    <script>
        mermaid.initialize({{ startOnLoad: true, theme: 'default' }});
    </script>
</body>
</html>
"""

    full_path = os.path.abspath(output_path)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(html_template)
    print(f"✅ HTML 报告已生成: {full_path}")
    return full_path


if __name__ == "__main__":
    # 测试可视化功能
    visualize_workflow(output_format="mermaid", show_ascii=True)
