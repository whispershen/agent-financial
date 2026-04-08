from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class RiskLevel(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

    @property
    def label(self):
        labels = {1: "低风险", 2: "中风险", 3: "高风险", 4: "极高风险"}
        return labels[self.value]


@dataclass
class RiskResult:
    rule_name: str
    risk_level: RiskLevel
    description: str
    evidence: str
    company_name: str


def rule_rd_efficiency(
    company_metrics: Dict, industry_avg: Dict
) -> Optional[RiskResult]:
    """
    Rule 1: 研发效率检测
    检测逻辑：研发费用增长 vs 营收增长
    异常条件：(rd_growth_rate - revenue_growth_rate) > 20%
    """
    rd_growth = company_metrics.get("rd_growth_rate")
    rev_growth = company_metrics.get("revenue_growth_rate")
    rd_ratio = company_metrics.get("rd_to_revenue_ratio")

    if rd_growth is None or rev_growth is None:
        return None

    gap = rd_growth - rev_growth

    if gap > 30:
        risk_level = RiskLevel.CRITICAL
        desc = f"研发投入增速远超营收增速{abs(gap):.1f}个百分点，严重资源浪费"
    elif gap > 20:
        risk_level = RiskLevel.HIGH
        desc = f"研发投入增速高于营收增速{abs(gap):.1f}个百分点，存在浪费风险"
    elif gap > 10:
        risk_level = RiskLevel.MEDIUM
        desc = f"研发投入增速略高于营收增速{abs(gap):.1f}个百分点，需关注"
    else:
        return None

    evidence = f"研发费用增长{rd_growth:.1f}%，营收增长{rev_growth:.1f}%，研发占营收比{rd_ratio:.1f if rd_ratio else 'N/A'}%"

    return RiskResult(
        rule_name="研发效率异常",
        risk_level=risk_level,
        description=desc,
        evidence=evidence,
        company_name=company_metrics.get("company_name", "Unknown"),
    )


def rule_employee_efficiency(
    company_metrics: Dict, industry_avg: Dict
) -> Optional[RiskResult]:
    """
    Rule 2: 人效检测
    检测逻辑：人均营收 = 营收 / 员工数
    异常条件：人均营收 < 行业平均的 50%
    """
    revenue = company_metrics.get("revenue")
    employees = company_metrics.get("employee_count")

    if revenue is None or employees is None or employees == 0:
        return None

    per_capita = revenue * 100000000 / employees

    industry_avg_revenue = industry_avg.get("avg_revenue")
    industry_count = 1

    if industry_avg_revenue and industry_avg_revenue > 0:
        industry_per_capita = industry_avg_revenue * 100000000 / 100
        threshold = industry_per_capita * 0.5

        if per_capita < threshold * 0.5:
            risk_level = RiskLevel.HIGH
            desc = f"人均营收仅{per_capita / 10000:.1f}万元，低于行业平均50%以上，严重人效低下"
        elif per_capita < threshold:
            risk_level = RiskLevel.MEDIUM
            desc = f"人均营收{per_capita / 10000:.1f}万元，低于行业平均水平，需优化"
        else:
            return None

        evidence = f"公司人均营收{per_capita / 10000:.1f}万元，行业平均约{industry_per_capita / 10000:.1f}万元"
    else:
        if per_capita < 500000:
            risk_level = RiskLevel.MEDIUM
            desc = f"人均营收仅{per_capita / 10000:.1f}万元，低于合理水平"
            evidence = f"公司人均营收{per_capita / 10000:.1f}万元"
        else:
            return None

    return RiskResult(
        rule_name="人效异常",
        risk_level=risk_level,
        description=desc,
        evidence=evidence,
        company_name=company_metrics.get("company_name", "Unknown"),
    )


def rule_profit_quality(
    company_metrics: Dict, industry_avg: Dict
) -> Optional[RiskResult]:
    """
    Rule 3: 利润质量检测
    检测逻辑：现金流/净利润比率
    异常条件：比率 < 0.8（利润缺乏现金流支撑）
    """
    cash_flow = company_metrics.get("cash_flow")
    net_profit = company_metrics.get("net_profit")
    profit_margin = company_metrics.get("profit_margin")

    if cash_flow is None or net_profit is None:
        return None

    if net_profit == 0:
        return None

    ratio = cash_flow / net_profit if net_profit > 0 else 0

    if ratio < 0:
        risk_level = RiskLevel.CRITICAL
        desc = "现金流为负但账面盈利，利润质量存疑"
    elif ratio < 0.5:
        risk_level = RiskLevel.HIGH
        desc = f"现金流/净利润比率仅{ratio:.2f}，利润缺乏现金支撑"
    elif ratio < 0.8:
        risk_level = RiskLevel.MEDIUM
        desc = f"现金流/净利润比率{ratio:.2f}低于健康水平，需关注"
    else:
        return None

    evidence = f"现金流{cash_flow:.2f}亿元，净利润{net_profit:.2f}亿元，利润率{profit_margin:.1f if profit_margin else 'N/A'}%"

    return RiskResult(
        rule_name="利润质量异常",
        risk_level=risk_level,
        description=desc,
        evidence=evidence,
        company_name=company_metrics.get("company_name", "Unknown"),
    )


def apply_all_rules(company_metrics: Dict, industry_avg: Dict) -> List[RiskResult]:
    """Apply all risk rules to a company's metrics"""
    results = []

    for rule_func in [
        rule_rd_efficiency,
        rule_employee_efficiency,
        rule_profit_quality,
    ]:
        result = rule_func(company_metrics, industry_avg)
        if result:
            results.append(result)

    return results


def rank_companies_by_risk(
    all_metrics: List[Dict], industry_avg: Dict
) -> List[Tuple[Dict, List[RiskResult], int]]:
    """Rank companies by total risk score"""
    company_risks = []

    for metrics in all_metrics:
        risks = apply_all_rules(metrics, industry_avg)
        if risks:
            score = sum(r.risk_level.value for r in risks)
            company_risks.append((metrics, risks, score))

    company_risks.sort(key=lambda x: x[2], reverse=True)

    return company_risks


def get_risk_level_from_score(score: int) -> RiskLevel:
    """Convert numeric score to risk level"""
    if score >= 6:
        return RiskLevel.CRITICAL
    elif score >= 4:
        return RiskLevel.HIGH
    elif score >= 2:
        return RiskLevel.MEDIUM
    else:
        return RiskLevel.LOW


if __name__ == "__main__":
    test_metrics = {
        "company_name": "测试公司",
        "revenue": 100,
        "net_profit": 10,
        "cash_flow": 5,
        "rd_expense": 30,
        "employee_count": 1000,
        "rd_growth_rate": 50,
        "revenue_growth_rate": 10,
        "profit_margin": 10,
        "rd_to_revenue_ratio": 30,
    }

    industry_avg = {"avg_revenue": 150, "avg_rd_growth": 15, "avg_revenue_growth": 12}

    risks = apply_all_rules(test_metrics, industry_avg)
    for r in risks:
        print(f"[{r.risk_level.value}] {r.rule_name}: {r.description}")
