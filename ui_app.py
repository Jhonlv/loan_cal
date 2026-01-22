# ui_app.py
import asyncio
import flet as ft
from loan_calculator import LoanParams, MortgagePrepaymentCalculator
from typing import Dict, Any
import json
from typing import Optional


async def set_to_clipboard(page, text_to_copy):
    await ft.Clipboard().set(text_to_copy.value)
    page.show_dialog(ft.SnackBar("Text copied to clipboard"))

def main(page: ft.Page):
    page.fonts = {
        "SourceHanSansSC": "font/SourceHanSansSC-VF.ttf"  # 使用相对路径，key 是名称
    }

    page.theme = ft.Theme(
        font_family="SourceHanSansSC",  # 中文默认字体
        text_theme=ft.TextTheme(
            body_large=ft.TextStyle(font_family="SourceHanSansSC", size=14, color=ft.Colors.ON_PRIMARY),
            body_medium=ft.TextStyle(font_family="SourceHanSansSC", size=13, color=ft.Colors.ON_PRIMARY),
            body_small=ft.TextStyle(font_family="SourceHanSansSC", size=12, color=ft.Colors.ON_PRIMARY),
        )
    )
    page.title = "🏠 房贷提前还贷计算器"
    page.bgcolor = "#F8F9FA"
    page.padding = 20
    page.scroll = "auto"
    page.theme_mode = "dark"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    # 配色
    primary_color = "#0A2463"
    secondary_color = "#1A458C"
    card_bg = "#FFFFFF"
    border_color = "#E0E0E0"
    error_color = "#D32F2F"
    bgcolor = "#F8F9FA"
    text_color = '#1A1A1A'


    # 两组参数
    params1 = LoanParams(
        original_loan_amount=100,
        base_interest_rate=4.3,
        bp_adjustment=20,
        total_periods=360,
        repayment_method="equal_principal_interest",
        is_combo_loan=False,
        fund_loan_amount=0,
        fund_rate=3.1,
        first_repayment_date="2024-01",
        prepayment_date="2026-01",
        prepayment_amount=100000,
        prepayment_type="reduce_monthly"
    )
    params2 = LoanParams(
        original_loan_amount=100,
        base_interest_rate=4.3,
        bp_adjustment=20,
        total_periods=360,
        repayment_method="equal_principal_interest",
        is_combo_loan=False,
        fund_loan_amount=0,
        fund_rate=3.1,
        first_repayment_date="2024-01",
        prepayment_date="2026-01",
        prepayment_amount=100000,
        prepayment_type="reduce_monthly"
    )

    params_ref = [params1, params2]

    # 工具函数
    def get_field(label, value, width=200, numeric=False, hint=""):
        return ft.TextField(
            label=label,
            value=str(value),
            expand=True,
            width=width,
            hint_text=hint,
            label_style=ft.TextStyle(
                color=secondary_color,
                size=15,  # 适中字号
                weight=ft.FontWeight.BOLD,  # ✅ 加粗，突出字段
            ),
            text_style=ft.TextStyle(weight=ft.FontWeight.BOLD,color=text_color),
            text_align=ft.TextAlign.RIGHT,
            border=ft.InputBorder.OUTLINE,
            border_color=border_color,
            on_change=lambda e: update_preview(),
            on_blur=lambda e: validate_field(e.control, numeric)
        )

    def get_dropdown(label, options, value, width=200):
        dropdown = ft.Dropdown(
            label=label,
            options=[ft.dropdown.Option(o) for o in options],
            label_style=ft.TextStyle(
                color=secondary_color,
                size=15,  # 适中字号
                weight=ft.FontWeight.BOLD,  # ✅ 加粗，突出字段
            ),
            text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, color=text_color),
            # menu_style=ft.MenuStyle(
            #     bgcolor=bgcolor,
            # ),
            value=value,
            width=width,
            expand=True,
            border=ft.InputBorder.OUTLINE,
            border_color=border_color,
            on_text_change=lambda e: update_preview()
        )
        return dropdown

    def validate_field(field, numeric=False):
        try:
            if numeric:
                val = float(field.value)
                if val <= 0:
                    field.error_text = "必须大于0"
                else:
                    field.error_text = ""
            else:
                field.error_text = ""
            field.update()
        except:
            field.error_text = "输入无效"
            field.update()

    def update_preview():
        pass

    def show_error(msg: str):
        page.dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("⚠️ 错误", color=error_color),
            content=ft.Text(msg, color=ft.Colors.ON_SURFACE),
            actions=[ft.TextButton("确定", on_click=lambda e: close_dialog())],
        )
        page.dialog.open = True
        page.update()

    def close_dialog():
        page.dialog.open = False
        page.update()

    def load_params_from_form(index: int) -> Optional[LoanParams]:
        params = params_ref[index]
        try:
            params.original_loan_amount = float(form_fields[index]["loan_amount"].value or 0)
            params.base_interest_rate = float(form_fields[index]["base_rate"].value or 0)
            params.bp_adjustment = float(form_fields[index]["bp_adjustment"].value or 0)
            params.total_periods = int(form_fields[index]["total_periods"].value or 360)
            if form_fields[index]["repayment_method"].value == '等额本息':
                params.repayment_method = "equal_principal_interest"
            elif form_fields[index]["repayment_method"].value == '等额本金':
                params.repayment_method = "equal_principal"
            else:
                params.repayment_method = "equal_principal_interest"
            params.is_combo_loan = form_fields[index]["is_combo_loan"].value == "是"
            params.fund_loan_amount = float(form_fields[index]["fund_loan_amount"].value or 0)
            params.fund_rate = float(form_fields[index]["fund_rate"].value or 3.1)
            params.first_repayment_date = form_fields[index]["first_repayment_date"].value or "2024-01"
            params.prepayment_date = form_fields[index]["prepayment_date"].value or "2026-01"
            params.prepayment_amount = float(form_fields[index]["prepayment_amount"].value or 0)
            params.prepayment_type = form_fields[index]["prepayment_type"].value or "reduce_monthly"
            if form_fields[index]["prepayment_type"].value == '降低月供':
                params.prepayment_type = "reduce_monthly"
            elif form_fields[index]["prepayment_type"].value == '减少期数':
                params.prepayment_type = "reduce_periods"
            else:
                params.prepayment_type = "reduce_monthly"
        except Exception as e:
            show_error(f"参数解析失败：{e}")
            return None
        return params

    def calculate_and_show_result(index: int):
        params = load_params_from_form(index)
        if not params:
            return
        try:
            print(params)
            calculator = MortgagePrepaymentCalculator(params)
            result = calculator.calculate_prepayment_details()
            for key, value in result.items():
                print(f"{key}: {value}")
            display_result(result, index + 1)
        except Exception as e:
            show_error(f"计算失败：{e}")

    def display_result(result: Dict[str, Any], case_num: int):
        result_cards = []
        for key, value in result.items():
            if isinstance(value, (int, float)):
                value = round(value, 2)
            result_cards.append(
                ft.Container(
                    content=ft.Row([
                        ft.Text(f"{key}:", weight=ft.FontWeight.BOLD, width=180),
                        ft.Text(str(value), size=15, weight=ft.FontWeight.BOLD, color=text_color)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    padding=10,
                    margin=ft.Margin.symmetric(vertical=2),
                    bgcolor=card_bg,
                    border_radius=8,
                    border=ft.Border.all(1, border_color)
                )
            )
        card = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Text(f"📊 计算结果（方案 {case_num}）", size=18, weight=ft.FontWeight.BOLD, color=primary_color),
                    ft.Divider(color=border_color),
                    *result_cards,
                    ft.Button(
                        "复制结果",
                        icon=ft.Icons.COPY,
                        on_click=set_to_clipboard(page, json.dumps(result, ensure_ascii=False, indent=2)),
                        style=ft.ButtonStyle(bgcolor=secondary_color, color=ft.Colors.WHITE)
                    )
                ], spacing=8),
                padding=15,
                bgcolor=card_bg,
                border_radius=12,
                width=800
            ),
            elevation=4,
            margin=ft.Margin.only(bottom=15),
        )
        result_container.controls.append(card)
        page.update()

    def clear_result():
        result_container.controls.clear()
        page.update()


    # 表单字段
    form_fields = [
        {
            "loan_amount": get_field("贷款总额（万元）", 100, numeric=True, hint="如：100"),
            "base_rate": get_field("基准利率（%）", 3.5, numeric=True, hint="如：4.3"),
            "bp_adjustment": get_field("BP加减点", 60, numeric=True, hint="如：+20"),
            "total_periods": get_field("总期数（月）", 360, numeric=True, hint="如：360"),
            "repayment_method": get_dropdown("还款方式", ["等额本息", "等额本金"], "等额本息"),
            "is_combo_loan": get_dropdown("是否组合贷", ["是", "否"], "否"),
            "fund_loan_amount": get_field("公积金贷款额（万元）", 0, numeric=True, hint="组合贷时填写"),
            "fund_rate": get_field("公积金利率（%）", 3.1, numeric=True, hint="如：3.1"),
            "first_repayment_date": get_field("首期还款年月", "2024-01", hint="格式：YYYY-MM"),
            "prepayment_date": get_field("计划提前还款年月", "2026-01", hint="格式：YYYY-MM"),
            "prepayment_amount": get_field("提前还款金额", 100000, numeric=True, hint="如：100000"),
            "prepayment_type": get_dropdown("提前还款方式", ["降低月供", "减少期数"], "降低月供"),
        },
        {
            "loan_amount": get_field("贷款总额（万元）", 100, numeric=True, hint="如：100"),
            "base_rate": get_field("基准利率（%）", 3.5, numeric=True, hint="如：4.3"),
            "bp_adjustment": get_field("BP加减点", 60, numeric=True, hint="如：+20"),
            "total_periods": get_field("总期数（月）", 360, numeric=True, hint="如：360"),
            "repayment_method": get_dropdown("还款方式", ["等额本息", "等额本金"], "等额本息"),
            "is_combo_loan": get_dropdown("是否组合贷", ["是", "否"], "否"),
            "fund_loan_amount": get_field("公积金贷款额（万元）", 0, numeric=True, hint="组合贷时填写"),
            "fund_rate": get_field("公积金利率（%）", 3.1, numeric=True, hint="如：3.1"),
            "first_repayment_date": get_field("首期还款年月", "2024-01", hint="格式：YYYY-MM"),
            "prepayment_date": get_field("计划提前还款年月", "2026-01", hint="格式：YYYY-MM"),
            "prepayment_amount": get_field("提前还款金额", 100000, numeric=True, hint="如：100000"),
            "prepayment_type": get_dropdown("提前还款方式", ["降低月供", "减少期数"], "降低月供"),
        }
    ]

    # 布局
    title = ft.Text("🏠 房贷提前还贷计算器", size=28, weight=ft.FontWeight.BOLD, color=primary_color, text_align=ft.TextAlign.CENTER)
    desc = ft.Text("清晰计算 科学决策", size=18,  color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER, width=800)

    form_container = ft.Container(
        content=ft.Column([
            ft.Text("📝 还款方案 1", size=18, weight=ft.FontWeight.BOLD, color=primary_color),
            ft.Row([
                form_fields[0]["loan_amount"],
                form_fields[0]["base_rate"],
                form_fields[0]["bp_adjustment"],
                form_fields[0]["total_periods"],
            ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                spacing=10),
            ft.Row([
                form_fields[0]["repayment_method"],
                form_fields[0]["is_combo_loan"],
                form_fields[0]["fund_loan_amount"],
                form_fields[0]["fund_rate"],
            ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                spacing=10),
            ft.Row([
                form_fields[0]["first_repayment_date"],
                form_fields[0]["prepayment_date"],
                form_fields[0]["prepayment_amount"],
                form_fields[0]["prepayment_type"],
            ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                spacing=10),
            ft.Button("计算", icon=ft.Icons.CALCULATE, on_click=lambda e: calculate_and_show_result(0),
                      style=ft.ButtonStyle(bgcolor=secondary_color, color=ft.Colors.WHITE)),

            ft.Divider(color=border_color, thickness=1),

            ft.Text("📝  还款方案 2", size=18, weight=ft.FontWeight.BOLD, color=primary_color),
            ft.Row([
                form_fields[1]["loan_amount"],
                form_fields[1]["base_rate"],
                form_fields[1]["bp_adjustment"],
                form_fields[1]["total_periods"],
            ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                spacing=10),
            ft.Row([
                form_fields[1]["repayment_method"],
                form_fields[1]["is_combo_loan"],
                form_fields[1]["fund_loan_amount"],
                form_fields[1]["fund_rate"],
            ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                spacing=10),
            ft.Row([
                form_fields[1]["first_repayment_date"],
                form_fields[1]["prepayment_date"],
                form_fields[1]["prepayment_amount"],
                form_fields[1]["prepayment_type"],
            ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                spacing=10),
            ft.Button(
                "计算",
                icon=ft.Icons.CALCULATE,
                on_click=lambda e: calculate_and_show_result(1),
                style=ft.ButtonStyle(bgcolor=secondary_color, color=ft.Colors.WHITE)
            ),
        ]),
        padding=20,
        bgcolor=card_bg,
        border_radius=12,
        border=ft.Border.all(1, border_color),
        width=800,
        alignment=ft.Alignment.CENTER,
    )

    result_container = ft.Column([])

    page.add(
        ft.Container(
            content=ft.Column([
                title,
                desc,
                ft.Divider(height=20),
                form_container,
                ft.Divider(height=20),
                ft.Row([
                    ft.Text("🔍 还款详情", size=18, weight=ft.FontWeight.BOLD, color=primary_color),
                    ft.Button("清空结果", icon=ft.Icons.CLEAR, on_click=lambda e: clear_result(),
                              style=ft.ButtonStyle(bgcolor=secondary_color, color=ft.Colors.WHITE)),
                    ],
                    width=800,
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                ),
                result_container
                ],
                alignment=ft.MainAxisAlignment.START,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            width=1000,
            expand=True,
            alignment=ft.Alignment.CENTER,
        )
    )

    page.update()


if __name__ == "__main__":
    ft.run(main,view=ft.AppView.WEB_BROWSER, port=8080)