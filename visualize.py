"""
LangGraph 旅行规划工作流 - 可视化模块
支持 Mermaid 图、PNG 图片、ASCII 图等多种输出格式
"""
import os
from typing import Optional

from graph import get_compiled_graph, create_travel_planning_graph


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
            background: #f5f5f5;
        }}
        .container {{
            background: white;
            border-radius: 10px;
            padding: 30px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #34495e;
            margin-top: 30px;
        }}
        .mermaid {{
            background: #fafafa;
            padding: 20px;
            border-radius: 5px;
            text-align: center;
        }}
        .result-section {{
            background: #ecf0f1;
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
        }}
        .info-box {{
            display: inline-block;
            padding: 10px 20px;
            margin: 5px;
            border-radius: 5px;
        }}
        .transport {{ background: #e74c3c; color: white; }}
        .accommodation {{ background: #9b59b6; color: white; }}
        .attraction {{ background: #27ae60; color: white; }}
        .cost {{ background: #f39c12; color: white; font-size: 1.2em; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🧳 LangGraph 旅行规划工作流报告</h1>
        
        <h2>📊 工作流结构图</h2>
        <div class="mermaid">
{mermaid_code}
        </div>
        
        <h2>📋 规划结果</h2>
        <div class="result-section">
            <p><strong>出发地:</strong> {execution_result.get('origin', 'N/A')}</p>
            <p><strong>目的地:</strong> {execution_result.get('destination', 'N/A')}</p>
            <p><strong>日期:</strong> {execution_result.get('start_date', 'N/A')} 至 {execution_result.get('end_date', 'N/A')}</p>
        </div>
        
        <h2>💰 费用明细</h2>
        <div class="info-box cost">总费用: ¥{execution_result.get('total_cost', 0):.2f}</div>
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
