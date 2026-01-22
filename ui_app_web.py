import asyncio
import flet as ft
from loan_calculator import LoanParams, MortgagePrepaymentCalculator
from typing import Dict, Any, Optional

# --- 样式常量优化 ---
PRIMARY_COLOR = "#1E3A8A"
SECONDARY_COLOR = "#3B82F6"
ACCENT_COLOR = "#059669"
BG_COLOR = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT_MAIN = "#1E293B"
TEXT_DIM = "#334155"  # 加深颜色确保小标题清晰可见


def main(page: ft.Page):
    # 字体与主题配置
    page.fonts = {"SourceHanSansSC": "font/SourceHanSansSC-VF.ttf"}
    page.theme = ft.Theme(font_family="SourceHanSansSC")
    page.title = "房贷提前还贷对比工具"
    page.bgcolor = BG_COLOR
    page.padding = 30
    page.scroll = "auto"
    page.theme_mode = "light"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    # --- UI 组件工厂 ---
    def create_input_field(label, value, icon_data):
        return ft.TextField(
            label=label,
            value=str(value),
            prefix_icon=icon_data,
            border_radius=10,
            text_size=14,
            height=50,
            border_color="#CBD5E1",
            focused_border_color=SECONDARY_COLOR,
            # 优化：加粗并调大标签字号
            label_style=ft.TextStyle(color=TEXT_DIM, size=13, weight=ft.FontWeight.BOLD),
            text_style=ft.TextStyle(color=TEXT_MAIN, weight=ft.FontWeight.W_500),
            expand=True
        )

    def create_dropdown(label, options, value, icon_data):
        return ft.Dropdown(
            label=label,
            value=value,
            options=[ft.dropdown.Option(o) for o in options],
            leading_icon=icon_data,
            border_radius=10,
            height=50,
            border_color="#CBD5E1",
            label_style=ft.TextStyle(color=TEXT_DIM, size=13, weight=ft.FontWeight.BOLD),
            text_style=ft.TextStyle(color=TEXT_MAIN, size=14),
            content_padding=ft.Padding.symmetric(horizontal=10),
            expand=True
        )

    # --- 方案表单构建 ---
    def build_form_column(index: int):
        # 第一行：贷款总额度  商贷利率 BP加减点
        loan_amount = create_input_field("贷款总额(万元)", 168, ft.Icons.MONEY)
        base_rate = create_input_field("商贷利率(%)", 3.5, ft.Icons.PERCENT)
        bp_adjustment = create_input_field("BP加减点", -90, ft.Icons.PLUS_ONE)

        # 第二行：是否组合贷 公积金贷款额度 公积金利率
        is_combo = create_dropdown("是否组合贷", ["是", "否"], "否", ft.Icons.ACCOUNT_BALANCE)
        fund_loan_amount = create_input_field("公积金贷款(万元)", 0, ft.Icons.HOME_REPAIR_SERVICE)
        fund_rate = create_input_field("公积金利率(%)", 3.1, ft.Icons.PERCENT)

        # 第三行：总期数 首期还款年月 还款方式
        total_periods = create_input_field("总期数(月)", 360, ft.Icons.TIMER)
        first_date = create_input_field("首期还款年月", "2024-01", ft.Icons.CALENDAR_TODAY)
        repayment_method = create_dropdown("还款方式", ["等额本息", "等额本金"], "等额本息", ft.Icons.LIST)

        # 第四行：提前还款金额 计划还款年月 提前还款方式
        pre_amount = create_input_field("提前还款金额(元)", 100000, ft.Icons.ADD_CARD)
        pre_date = create_input_field("计划还款年月", "2026-01", ft.Icons.CALENDAR_MONTH)
        prepayment_type = create_dropdown("提前还款方式", ["降低月供", "减少期数"],
                                          "降低月供" if index == 0 else "减少期数", ft.Icons.SETTINGS_OUTLINED)

        fields = {
            "loan_amount": loan_amount,
            "base_rate": base_rate,
            "bp_adjustment": bp_adjustment,
            "total_periods": total_periods,
            "repayment_method": repayment_method,
            "prepayment_amount": pre_amount,
            "prepayment_date": pre_date,
            "prepayment_type": prepayment_type,
            "first_repayment_date": first_date,
            "is_combo_loan": is_combo,
            "fund_loan_amount": fund_loan_amount,
            "fund_rate": fund_rate
        }

        container = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.EDIT_NOTE, color=PRIMARY_COLOR, size=24),
                    ft.Text(f"方案 {index + 1} 配置", size=18, weight=ft.FontWeight.BOLD, color=PRIMARY_COLOR)
                ]),
                ft.Divider(height=5, color="transparent"),
                # 按行组织布局
                ft.Row([loan_amount, base_rate, bp_adjustment], spacing=10),
                ft.Row([is_combo, fund_loan_amount, fund_rate], spacing=10),
                ft.Row([total_periods, first_date, repayment_method], spacing=10),
                ft.Row([pre_amount, pre_date, prepayment_type], spacing=10),
            ], spacing=12),
            padding=25,
            bgcolor=CARD_BG,
            border_radius=15,
            border=ft.Border.all(1, "#E2E880"),
            expand=True
        )
        return container, fields

    # --- 结果详情展示组件 ---
    def create_detail_row(label, value, is_important=False):
        return ft.Container(
            content=ft.Row([
                ft.Text(label, size=14, color=TEXT_DIM, weight=ft.FontWeight.W_600),
                ft.Text(value, size=15, color=PRIMARY_COLOR if not is_important else ACCENT_COLOR,
                        weight=ft.FontWeight.BOLD if is_important else ft.FontWeight.W_600),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            padding=ft.Padding.symmetric(vertical=8),
            border=ft.Border.only(bottom=ft.BorderSide(1, "#F1F5F9"))
        )

    res_content1 = ft.Ref[ft.Column]()
    res_content2 = ft.Ref[ft.Column]()

    def build_detail_result_card(index, ref):
        return ft.Container(
            content=ft.Column(
                ref=ref,
                controls=[
                    ft.Row([ft.Icon(ft.Icons.ANALYTICS, color=PRIMARY_COLOR),
                            ft.Text(f"方案 {index + 1} 计算详情", size=16, weight="bold", color=PRIMARY_COLOR)]),
                    ft.Container(
                        ft.Text("等待计算...", color=TEXT_DIM, italic=True),
                        padding=40,
                        alignment=ft.Alignment(0, 0)  # 修正 Bug 点
                    )
                ],
                scroll=ft.ScrollMode.ADAPTIVE
            ),
            padding=25, bgcolor=CARD_BG, border_radius=15, border=ft.Border.all(1, "#E2E8F0"), expand=True
        )

    form1_ui, fields1 = build_form_column(0)
    form2_ui, fields2 = build_form_column(1)

    def run_calculation(e):
        try:
            for i, fields in enumerate([fields1, fields2]):
                # 安全获取数值辅助函数
                def get_val(f):
                    return float(f.value) if f.value else 0.0

                p = LoanParams(
                    original_loan_amount=get_val(fields["loan_amount"]),
                    base_interest_rate=get_val(fields["base_rate"]),
                    bp_adjustment=get_val(fields["bp_adjustment"]),
                    total_periods=int(get_val(fields["total_periods"])),
                    repayment_method="equal_principal_interest" if fields[
                                                                       "repayment_method"].value == "等额本息" else "equal_principal",
                    is_combo_loan=(fields["is_combo_loan"].value == "是"),
                    fund_loan_amount=get_val(fields["fund_loan_amount"]),  # 已修复字段名
                    fund_rate=get_val(fields["fund_rate"]),  # 已修复字段名
                    first_repayment_date=fields["first_repayment_date"].value,
                    prepayment_date=fields["prepayment_date"].value,
                    prepayment_amount=get_val(fields["prepayment_amount"]),
                    prepayment_type="reduce_monthly" if fields[
                                                            "prepayment_type"].value == "降低月供" else "reduce_periods"
                )

                calc = MortgagePrepaymentCalculator(p)
                res = calc.calculate_prepayment_details()

                ref = res_content1 if i == 0 else res_content2
                ref.current.controls = [
                    ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, color=ACCENT_COLOR),
                            ft.Text(f"方案 {i + 1} 计算结果", size=18, weight="bold", color=PRIMARY_COLOR)]),
                    ft.Divider(height=15),
                    create_detail_row("已还款期数", f"{res.get('已还款期数', 0)} 期"),
                    create_detail_row("还款前月供(合计)", f"¥ {res.get('提前还款前月供', 0):,.2f}"),
                    create_detail_row("还款前剩余本金", f"¥ {res.get('提前还款前剩余本金', 0):,.2f}"),
                    ft.Divider(height=10, color="transparent"),
                    create_detail_row("还款后剩余总本金", f"¥ {res.get('提前还款后剩余本金', 0):,.2f}"),
                    create_detail_row("新月供 (合计首月)", f"¥ {res.get('新月供(首月)', 0):,.2f}", True),
                    create_detail_row("节省总期数", f"{res.get('节省期数', 0)} 个月", True),
                    create_detail_row("节省总利息支出", f"¥ {res.get('节省利息总额', 0):,.2f}", True),
                ]
            page.update()
        except Exception as ex:
            page.overlay.append(ft.SnackBar(ft.Text(f"计算失败: {ex}"), open=True))
            page.update()

    # --- 主页面布局 ---
    page.add(
        ft.Container(
            content=ft.Column([
                ft.Text("🏠 房贷提前还贷计算器", size=32, weight="bold", color=PRIMARY_COLOR),
                ft.Text("助力科学还贷", size=15, color=TEXT_DIM),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            margin=ft.Margin.only(bottom=20)
        ),
        # 参数配置行
        ft.Row([form1_ui, form2_ui], spacing=25, vertical_alignment=ft.CrossAxisAlignment.START),
        ft.Divider(height=25, color="transparent"),
        # 计算按钮
        ft.FilledButton(
            content=ft.Row([ft.Icon(ft.Icons.CALCULATE), ft.Text("开始对比分析", size=17, weight="bold")],
                           alignment=ft.MainAxisAlignment.CENTER, tight=True),
            on_click=run_calculation,
            style=ft.ButtonStyle(bgcolor=PRIMARY_COLOR, color=ft.Colors.WHITE,
                                 shape=ft.RoundedRectangleBorder(radius=10)),
            width=500, height=55,
        ),
        ft.Divider(height=25, color="transparent"),
        # 结果详情行
        ft.Row([
            build_detail_result_card(0, res_content1),
            build_detail_result_card(1, res_content2),
        ], spacing=25, vertical_alignment=ft.CrossAxisAlignment.START)
    )


if __name__ == "__main__":
    ft.run(main,view=ft.AppView.WEB_BROWSER, port=8080)
    # flet run --web .\ui_app1.py -p 8080
