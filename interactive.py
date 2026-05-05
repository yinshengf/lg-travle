"""
交互确认模块 - 在子图执行过程中提供用户确认功能
"""
from typing import List, Dict, Any, Optional


def display_and_confirm_transportation(
    options: List[Dict[str, Any]],
    ai_selected_idx: int = 0,
    ai_reason: str = "AI推荐",
    interactive: bool = False
) -> Optional[Dict[str, Any]]:
    """
    展示交通方案并等待用户确认

    Args:
        options: 交通方案列表
        ai_selected_idx: AI 推荐的方案索引
        ai_reason: AI 推荐理由
        interactive: 是否启用交互模式

    Returns:
        用户选择的方案，如果无方案或取消则返回 None
    """
    if not options:
        return None

    # 展示所有方案
    print("\n" + "="*70)
    print("🚗 交通方案选择")
    print("="*70)
    for i, opt in enumerate(options):
        cost = opt.get('cost', '未知')
        cost_str = f"¥{cost}" if isinstance(cost, (int, float)) else "N/A"
        print(f"\n[{i+1}] {opt.get('type', '未知')} - {opt.get('name', '未知')}")
        print(
            f"    时间: {opt.get('departure_time', '未知')} → {opt.get('arrival_time', '未知')}")
        print(f"    费用: {cost_str}")
        if opt.get('info'):
            print(f"    信息: {opt.get('info', '')[:100]}")
    print("="*70)

    if interactive:
        # 交互模式：展示 AI 推荐并等待用户确认
        print(
            f"\n🤖 AI 推荐方案: [{ai_selected_idx+1}] {options[ai_selected_idx].get('name', '未知')}")
        print(f"   推荐理由: {ai_reason}")

        try:
            choice = input(
                f"\n请选择方案编号 (直接回车使用 AI 推荐，或输入 1-{len(options)}): "
            ).strip()

            if choice == "":
                # 使用 AI 推荐
                selected = options[ai_selected_idx]
                selected["selection_mode"] = "AI推荐"
                selected["ai_reason"] = ai_reason
                print(f"✅ 已选择 AI 推荐方案: {selected.get('name', '')}")
                return selected
            else:
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(options):
                    selected = options[choice_idx]
                    selected["selection_mode"] = "用户自选"
                    selected["ai_reason"] = "用户自定义选择"
                    print(f"✅ 已选择方案: {selected.get('name', '')}")
                    return selected
                else:
                    print("⚠️ 无效选择，使用 AI 推荐方案")
                    selected = options[ai_selected_idx]
                    selected["selection_mode"] = "AI推荐( fallback)"
                    selected["ai_reason"] = ai_reason
                    return selected
        except (EOFError, KeyboardInterrupt):
            print("\n⚠️ 跳过交互，使用 AI 推荐方案")
            selected = options[ai_selected_idx]
            selected["selection_mode"] = "AI推荐(非交互)"
            selected["ai_reason"] = ai_reason
            return selected
        except ValueError:
            print("⚠️ 无效输入，使用 AI 推荐方案")
            selected = options[ai_selected_idx]
            selected["selection_mode"] = "AI推荐(fallback)"
            selected["ai_reason"] = ai_reason
            return selected
    else:
        # 非交互模式：直接使用 AI 推荐
        selected = options[ai_selected_idx]
        selected["selection_mode"] = "AI自动"
        selected["ai_reason"] = ai_reason
        print(f"✅ AI 自动选择: {selected.get('name', '')}")
        return selected


def display_and_confirm_accommodation(
    options: List[Dict[str, Any]],
    nights: int = 1,
    ai_selected_idx: int = 0,
    ai_reason: str = "AI推荐",
    interactive: bool = False
) -> Optional[Dict[str, Any]]:
    """
    展示住宿方案并等待用户确认

    Args:
        options: 住宿方案列表
        nights: 住宿天数
        ai_selected_idx: AI 推荐的方案索引
        ai_reason: AI 推荐理由
        interactive: 是否启用交互模式

    Returns:
        用户选择的方案，如果无方案或取消则返回 None
    """
    if not options:
        return None

    # 展示所有方案
    print("\n" + "="*70)
    print("🏨 住宿方案选择")
    print("="*70)
    for i, opt in enumerate(options):
        price = opt.get('price_per_night', '未知')
        price_str = f"¥{price}/晚" if isinstance(price, (int, float)) else "N/A"
        total = price * nights if isinstance(price, (int, float)) else 'N/A'
        total_str = f"¥{total}" if isinstance(total, (int, float)) else "N/A"

        print(f"\n[{i+1}] {opt.get('name', '未知')}")
        print(
            f"    类型: {opt.get('type', '未知')} | 星级: {opt.get('star_rating', opt.get('rating', '未知'))}")
        print(f"    价格: {price_str} | {nights}晚总计: {total_str}")
        print(f"    位置: {opt.get('location', '未知')}")
        if opt.get('amenities'):
            print(f"    设施: {', '.join(opt.get('amenities', [])[:5])}")
    print("="*70)

    if interactive:
        # 交互模式
        print(
            f"\n🤖 AI 推荐方案: [{ai_selected_idx+1}] {options[ai_selected_idx].get('name', '未知')}")
        print(f"   推荐理由: {ai_reason}")

        try:
            choice = input(
                f"\n请选择方案编号 (直接回车使用 AI 推荐，或输入 1-{len(options)}): "
            ).strip()

            if choice == "":
                selected = options[ai_selected_idx]
                selected["selection_mode"] = "AI推荐"
                selected["ai_reason"] = ai_reason
                selected["nights"] = nights
                if isinstance(selected.get('price_per_night'), (int, float)):
                    selected["total_cost"] = selected['price_per_night'] * nights
                print(f"✅ 已选择 AI 推荐方案: {selected.get('name', '')}")
                return selected
            else:
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(options):
                    selected = options[choice_idx]
                    selected["selection_mode"] = "用户自选"
                    selected["ai_reason"] = "用户自定义选择"
                    selected["nights"] = nights
                    if isinstance(selected.get('price_per_night'), (int, float)):
                        selected["total_cost"] = selected['price_per_night'] * nights
                    print(f"✅ 已选择方案: {selected.get('name', '')}")
                    return selected
                else:
                    print("⚠️ 无效选择，使用 AI 推荐方案")
                    selected = options[ai_selected_idx]
                    selected["selection_mode"] = "AI推荐(fallback)"
                    selected["ai_reason"] = ai_reason
                    selected["nights"] = nights
                    if isinstance(selected.get('price_per_night'), (int, float)):
                        selected["total_cost"] = selected['price_per_night'] * nights
                    return selected
        except (EOFError, KeyboardInterrupt):
            print("\n⚠️ 跳过交互，使用 AI 推荐方案")
            selected = options[ai_selected_idx]
            selected["selection_mode"] = "AI推荐(非交互)"
            selected["ai_reason"] = ai_reason
            selected["nights"] = nights
            if isinstance(selected.get('price_per_night'), (int, float)):
                selected["total_cost"] = selected['price_per_night'] * nights
            return selected
        except ValueError:
            print("⚠️ 无效输入，使用 AI 推荐方案")
            selected = options[ai_selected_idx]
            selected["selection_mode"] = "AI推荐(fallback)"
            selected["ai_reason"] = ai_reason
            selected["nights"] = nights
            if isinstance(selected.get('price_per_night'), (int, float)):
                selected["total_cost"] = selected['price_per_night'] * nights
            return selected
    else:
        # 非交互模式
        selected = options[ai_selected_idx]
        selected["selection_mode"] = "AI自动"
        selected["ai_reason"] = ai_reason
        selected["nights"] = nights
        if isinstance(selected.get('price_per_night'), (int, float)):
            selected["total_cost"] = selected['price_per_night'] * nights
        print(f"✅ AI 自动选择: {selected.get('name', '')}")
        return selected


def display_attraction_summary(
    attractions: List[Dict[str, Any]],
    itinerary: Optional[Dict[str, Any]] = None,
    interactive: bool = False
) -> bool:
    """
    展示景点推荐并等待用户确认

    Args:
        attractions: 景点列表
        itinerary: 行程安排
        interactive: 是否启用交互模式

    Returns:
        用户是否确认（交互模式下），非交互模式下始终返回 True
    """
    if not attractions:
        print("⚠️ 无景点推荐")
        return False

    # 展示景点
    print("\n" + "="*70)
    print("🎯 景点推荐")
    print("="*70)
    for i, attr in enumerate(attractions):
        cost = attr.get('cost', '未知')
        cost_str = f"¥{cost}" if isinstance(cost, (int, float)) else "N/A"
        print(f"\n[{i+1}] {attr.get('name', '未知')}")
        print(f"    类型: {attr.get('type', '未知')}")
        print(f"    门票: {cost_str}")
        print(f"    推荐时长: {attr.get('duration', '未知')}")
        if attr.get('description'):
            print(f"    简介: {attr.get('description', '')[:100]}")

    if itinerary:
        total_cost = itinerary.get('total_cost', 0)
        print(f"\n💰 预估景点总费用: ¥{total_cost:.2f}")
    print("="*70)

    if interactive:
        try:
            confirm = input("\n是否接受此景点推荐？(y/n，默认 y): ").strip().lower()
            if confirm == 'n':
                print("⚠️ 用户拒绝景点推荐")
                return False
            else:
                print("✅ 用户确认景点推荐")
                return True
        except (EOFError, KeyboardInterrupt):
            print("\n⚠️ 跳过交互，默认接受")
            return True
    else:
        print("✅ AI 自动生成景点推荐")
        return True
