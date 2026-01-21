
import datetime
import math
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class LoanParams:
    """贷款基础参数类"""
    original_loan_amount: float  # 原贷款金额（万元）
    base_interest_rate: float  # 基准利率（年利率，如4.3表示4.3%）
    bp_adjustment: float  # BP加减点（1BP=0.01%）
    total_periods: int  # 原贷款总期数（月）
    repayment_method: str = "equal_principal_interest"  # equal_principal_interest / equal_principal
    is_combo_loan: bool = False  # 是否组合贷
    fund_loan_amount: float = 0  # 公积金贷款金额（万元）
    fund_rate: float = 3.1  # 公积金利率
    first_repayment_date: str = ""  # 格式：YYYY-MM
    prepayment_date: str = ""  # 格式：YYYY-MM
    prepayment_amount: float = 0  # 提前还款金额（元，注意单位是元）
    prepayment_type: str = "reduce_monthly"  # reduce_monthly / reduce_periods


class MortgagePrepaymentCalculator:
    """房贷提前还贷计算器（修正优化版）"""

    def __init__(self, params: LoanParams):
        self.params = params
        # 实际商贷执行利率
        self.actual_rate = params.base_interest_rate + (params.bp_adjustment / 100)
        self.monthly_rate = self.actual_rate / 12 / 100
        self.fund_monthly_rate = params.fund_rate / 12 / 100

    def calculate_equal_principal_interest_monthly(self, principal: float, monthly_rate: float, periods: int) -> float:
        if monthly_rate == 0 or periods <= 0:
            return principal / periods if periods > 0 else 0
        return (principal * monthly_rate * (1 + monthly_rate) ** periods) / ((1 + monthly_rate) ** periods - 1)

    def calculate_equal_principal_monthly(self, principal: float, monthly_rate: float, total_periods: int,
                                          current_period: int) -> float:
        if total_periods <= 0: return 0
        monthly_principal = principal / total_periods
        remaining_p = principal - monthly_principal * (current_period - 1)
        return monthly_principal + remaining_p * monthly_rate

    def calculate_remaining_principal(self, principal: float, monthly_rate: float, total_periods: int,
                                      paid_periods: int, method: str) -> float:
        if paid_periods <= 0: return principal
        if paid_periods >= total_periods: return 0

        if method == "equal_principal_interest":
            return principal * ((1 + monthly_rate) ** total_periods - (1 + monthly_rate) ** paid_periods) / (
                        (1 + monthly_rate) ** total_periods - 1)
        else:
            return principal - (principal / total_periods) * paid_periods

    def _calc_total_interest(self, p: float, r: float, n: int, method: str) -> float:
        """计算剩余期限内的总利息"""
        if n <= 0 or p <= 0: return 0
        if method == "equal_principal_interest":
            monthly = self.calculate_equal_principal_interest_monthly(p, r, n)
            return monthly * n - p
        else:
            # 等额本金总利息公式: (n + 1) * p * r / 2
            return (n + 1) * p * r / 2

    def get_month_diff(self, start_date: str, end_date: str) -> int:
        start = datetime.datetime.strptime(start_date, "%Y-%m")
        end = datetime.datetime.strptime(end_date, "%Y-%m")
        return (end.year - start.year) * 12 + (end.month - start.month)

    def calculate_prepayment_details(self) -> dict:
        # 1. 初始化基础数据 (将万元转为元进行精密计算)
        comm_p_orig = (self.params.original_loan_amount - self.params.fund_loan_amount) * 10000
        fund_p_orig = self.params.fund_loan_amount * 10000
        paid_periods = self.get_month_diff(self.params.first_repayment_date, self.params.prepayment_date)
        old_remaining_periods = self.params.total_periods - paid_periods

        # 2. 计算提前还款时刻的剩余本金
        comm_rem = self.calculate_remaining_principal(comm_p_orig, self.monthly_rate, self.params.total_periods,
                                                      paid_periods, self.params.repayment_method)
        fund_rem = self.calculate_remaining_principal(fund_p_orig, self.fund_monthly_rate, self.params.total_periods,
                                                      paid_periods, self.params.repayment_method)
        total_rem_before = comm_rem + fund_rem

        # 3. 计算当前的月供金额 (用于参考)
        if self.params.repayment_method == "equal_principal_interest":
            m_comm_old = self.calculate_equal_principal_interest_monthly(comm_rem, self.monthly_rate,
                                                                         old_remaining_periods)
            m_fund_old = self.calculate_equal_principal_interest_monthly(fund_rem, self.fund_monthly_rate,
                                                                         old_remaining_periods)
        else:
            m_comm_old = self.calculate_equal_principal_monthly(comm_rem, self.monthly_rate, old_remaining_periods, 1)
            m_fund_old = self.calculate_equal_principal_monthly(fund_rem, self.fund_monthly_rate, old_remaining_periods,
                                                                1)

        pre_monthly_total = m_comm_old + m_fund_old

        # 4. 分配提前还款本金 (按剩余比例分配)
        comm_ratio = comm_rem / total_rem_before if total_rem_before > 0 else 0
        prepay_comm = self.params.prepayment_amount * comm_ratio
        prepay_fund = self.params.prepayment_amount * (1 - comm_ratio)

        new_comm_p = max(0, comm_rem - prepay_comm)
        new_fund_p = max(0, fund_rem - prepay_fund)

        # 5. 计算新还款计划
        new_periods = old_remaining_periods
        if self.params.prepayment_type == "reduce_monthly":
            new_periods = old_remaining_periods
        else:
            # 减少期数逻辑
            if self.params.repayment_method == "equal_principal_interest":
                # 公式法计算新期数 n = -log(1 - Pi/M) / log(1+i)
                def solve_n(p, i, m):
                    if p <= 1 or i <= 0: return 0
                    if p * i >= m: return 1  # 防止月供不足以覆盖利息
                    return math.ceil(-math.log(1 - (p * i) / m) / math.log(1 + i))

                n_comm = solve_n(new_comm_p, self.monthly_rate, m_comm_old)
                n_fund = solve_n(new_fund_p, self.fund_monthly_rate, m_fund_old)
                new_periods = max(n_comm, n_fund)
            else:
                # 等额本金：保持每月本金摊还额不变
                p_comm_fixed = comm_rem / old_remaining_periods if old_remaining_periods > 0 else 0
                n_comm = math.ceil(new_comm_p / p_comm_fixed) if p_comm_fixed > 0 else 0
                n_fund = math.ceil(new_fund_p / (fund_rem / old_remaining_periods)) if fund_rem > 0 else 0
                new_periods = max(n_comm, n_fund)

        # 计算新的月供
        if self.params.repayment_method == "equal_principal_interest":
            m_comm_new = self.calculate_equal_principal_interest_monthly(new_comm_p, self.monthly_rate, new_periods)
            m_fund_new = self.calculate_equal_principal_interest_monthly(new_fund_p, self.fund_monthly_rate,
                                                                         new_periods)
        else:
            m_comm_new = self.calculate_equal_principal_monthly(new_comm_p, self.monthly_rate, new_periods, 1)
            m_fund_new = self.calculate_equal_principal_monthly(new_fund_p, self.fund_monthly_rate, new_periods, 1)

        # 6. 计算利息节省
        old_int_total = self._calc_total_interest(comm_rem, self.monthly_rate, old_remaining_periods,
                                                  self.params.repayment_method) + \
                        self._calc_total_interest(fund_rem, self.fund_monthly_rate, old_remaining_periods,
                                                  self.params.repayment_method)

        new_int_total = self._calc_total_interest(new_comm_p, self.monthly_rate, new_periods,
                                                  self.params.repayment_method) + \
                        self._calc_total_interest(new_fund_p, self.fund_monthly_rate, new_periods,
                                                  self.params.repayment_method)

        return {
            "已还款期数": paid_periods,
            "剩余应还期数(提前还款前)": old_remaining_periods,
            "提前还款前剩余本金": round(total_rem_before, 2),
            "提前还款前月供": round(pre_monthly_total, 2),
            "提前还款方式": "减少期数" if self.params.prepayment_type == "reduce_periods" else "降低月供",
            "提前还款后剩余本金": round(new_comm_p + new_fund_p, 2),
            "新月供(首月)": round(m_comm_new + m_fund_new, 2),
            "还款期数(提前还款后)": new_periods,
            "节省期数": old_remaining_periods - new_periods,
            "节省利息总额": round(old_int_total - new_int_total, 2)
        }


# ------------------------------ 测试验证 ------------------------------
if __name__ == "__main__":

    # 示例1：纯商贷-等额本金-降低月供
    loan_params1 = LoanParams(original_loan_amount=1680000.0,
                              base_interest_rate=3.5,
                              bp_adjustment=-90.0,
                              total_periods=360,
                              repayment_method='equal_principal_interest',
                              is_combo_loan=False,
                              fund_loan_amount=0.0,
                              fund_rate=3.1,
                              first_repayment_date='2024-01',
                              prepayment_date='2026-01',
                              prepayment_amount=100000.0,
                              prepayment_type='reduce_monthly')
    calculator = MortgagePrepaymentCalculator(loan_params1)
    print(loan_params1)
    try:
        result = calculator.calculate_prepayment_details()
        print("=== 计算结果（纯商贷-等额本息-降低月供）===")
        for key, value in result.items():
            print(f"{key}: {value}")
    except Exception as e:
        print(f"计算出错：{e}")

    print("\n" + "-" * 50 + "\n")
    # 模拟用户之前的测试案例：减少期数
    loan_params = LoanParams(
        original_loan_amount=168.0,  # 168万
        base_interest_rate=3.5,
        bp_adjustment=-90.0,  # 实际利率2.7%
        total_periods=360,
        repayment_method='equal_principal_interest',
        first_repayment_date='2024-01',
        prepayment_date='2026-01',
        prepayment_amount=100000.0,  # 提前还10万
        prepayment_type='reduce_periods'
    )

    calc = MortgagePrepaymentCalculator(loan_params)
    res = calc.calculate_prepayment_details()
    print(loan_params)
    print(f"=== {res['提前还款方式']} 计算结果 ===")
    for k, v in res.items():
        print(f"{k}: {v}")