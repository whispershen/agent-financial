from typing import TypedDict, Annotated, Sequence
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from openai import OpenAI
import os
from dotenv import load_dotenv
from rag_engine import RAGEngine
from risk_rules import RiskLevel, RiskResult, apply_all_rules

load_dotenv()

ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY")
if not ZHIPU_API_KEY:
    raise ValueError("请设置环境变量 ZHIPU_API_KEY")

client = OpenAI(api_key=ZHIPU_API_KEY, base_url="https://open.bigmodel.cn/api/paas/v4")


class DebateState(TypedDict):
    messages: list
    evidence: dict
    verdict: str
    risk_level: str
    company_name: str
    metrics: dict
    industry_avg: dict


class DebateAgent:
    def __init__(self):
        self.rag = RAGEngine()
        self.model = "glm-4-flash"

    def bull_agent(self, state: DebateState) -> DebateState:
        company = state["company_name"]
        metrics = state["metrics"]
        evidence = state["evidence"]

        rd_context = self.rag.retrieve("研发投入 战略 技术攻坚", company, top_k=2)
        context_text = (
            "\n".join([f"【原文】{c['content']}" for c in rd_context])
            if rd_context
            else "无相关原文"
        )

        prompt = f"""你是多头智能体，为{company}的财务表现进行辩护。

公司财务数据：
- 研发费用增长: {metrics.get("rd_growth_rate", 0)}%
- 营收增长: {metrics.get("revenue_growth_rate", 0)}%
- 研发占营收比: {metrics.get("rd_to_revenue_ratio", 0)}%
- 净利润: {metrics.get("net_profit", 0)}亿元

从年报检索到的原文片段：
{context_text}

请从以下角度进行辩护：
1. 公司正处于技术攻坚期，高研发投入是为未来构建壁垒
2. 研发转化需要时间，短期指标不代表长期价值
3. 结合原文片段，有哪些管理层讨论支持你的观点？

请生成一段有力的辩护词（100字以内）。"""

        response = client.chat.completions.create(
            model=self.model, messages=[{"role": "user", "content": prompt}]
        )
        bull_opinion = response.choices[0].message.content

        new_messages = state["messages"] + [{"role": "多头", "content": bull_opinion}]
        evidence = state["evidence"].copy()
        evidence["bull_context"] = rd_context

        return {**state, "messages": new_messages, "evidence": evidence}

    def bear_agent(self, state: DebateState) -> DebateState:
        company = state["company_name"]
        metrics = state["metrics"]
        industry_avg = state["industry_avg"]
        evidence = state["evidence"]

        rd_context = self.rag.retrieve("研发效率 转化 浪费", company, top_k=2)
        context_text = (
            "\n".join([f"【原文】{c['content']}" for c in rd_context])
            if rd_context
            else "无相关原文"
        )

        prompt = f"""你是空头智能体，对{company}的财务表现提出质疑。

公司财务数据：
- 研发费用增长: {metrics.get("rd_growth_rate", 0)}%
- 营收增长: {metrics.get("revenue_growth_rate", 0)}%
- 研发占营收比: {metrics.get("rd_to_revenue_ratio", 0)}%
- 现金流: {metrics.get("cash_flow", 0)}亿元
- 净利润: {metrics.get("net_profit", 0)}亿元

行业平均数据：
- 行业平均研发转化率（营收增长/研发增长）: {industry_avg.get("avg_rev_growth", 0) / max(industry_avg.get("avg_rd_growth", 1), 1):.2f}
- 行业平均研发占营收比: {industry_avg.get("avg_rd_ratio", 0)}%

从年报检索到的原文片段：
{context_text}

请从以下角度进行质疑：
1. 研发转化率低于行业平均，存在资源错配风险
2. 现金流持续为负且无合理解释
3. 结合原文片段，有哪些证据支持你的质疑？

请生成一段有力的质疑（100字以内）。"""

        response = client.chat.completions.create(
            model=self.model, messages=[{"role": "user", "content": prompt}]
        )
        bear_opinion = response.choices[0].message.content

        new_messages = state["messages"] + [{"role": "空头", "content": bear_opinion}]
        evidence = state["evidence"].copy()
        evidence["bear_context"] = rd_context

        return {**state, "messages": new_messages, "evidence": evidence}

    def judge_agent(self, state: DebateState) -> DebateState:
        company = state["company_name"]
        metrics = state["metrics"]
        messages = state["messages"]

        debate_text = "\n".join([f"{m['role']}：{m['content']}" for m in messages])

        prompt = f"""你是裁判智能体，对{company}的财务表现做出最终裁决。

辩论过程：
{debate_text}

公司财务数据：
- 研发费用增长: {metrics.get("rd_growth_rate", 0)}%
- 营收增长: {metrics.get("revenue_growth_rate", 0)}%
- 现金流: {metrics.get("cash_flow", 0)}亿元
- 净利润: {metrics.get("net_profit", 0)}亿元

请综合多头和空头的观点，给出最终裁决：
1. 确认风险等级（高/中/低）
2. 生成最终结论（50字以内）
3. 提出具体建议（50字以内）

请按以下JSON格式返回：
{{"risk_level": "高/中/低", "verdict": "结论", "suggestion": "建议"}}
"""

        response = client.chat.completions.create(
            model=self.model, messages=[{"role": "user", "content": prompt}]
        )
        result = response.choices[0].message.content

        try:
            import json

            result_json = json.loads(result)
            risk_level = result_json.get("risk_level", "中")
            verdict = result_json.get("verdict", "")
            suggestion = result_json.get("suggestion", "")
        except:
            risk_level = "中"
            verdict = result
            suggestion = "建议进一步调查"

        return {
            **state,
            "risk_level": risk_level,
            "verdict": verdict + "\n建议：" + suggestion,
        }


class DebateGraph:
    def __init__(self):
        self.agent = DebateAgent()
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(DebateState)

        workflow.add_node("bull", self.agent.bull_agent)
        workflow.add_node("bear", self.agent.bear_agent)
        workflow.add_node("judge", self.agent.judge_agent)

        workflow.set_entry_point("bull")
        workflow.add_edge("bull", "bear")
        workflow.add_edge("bear", "judge")
        workflow.add_edge("judge", END)

        return workflow.compile()

    def run_debate(self, company_name: str, metrics: dict, industry_avg: dict) -> dict:
        initial_state: DebateState = {
            "messages": [],
            "evidence": {},
            "verdict": "",
            "risk_level": "中",
            "company_name": company_name,
            "metrics": metrics,
            "industry_avg": industry_avg,
        }

        result = self.graph.invoke(initial_state)
        return result


class SupervisorAgent:
    def __init__(self):
        self.debate_graph = DebateGraph()
        self.rag = RAGEngine()

    def scan_all_companies(self, all_metrics: list, industry_avg: dict) -> list:
        flagged_companies = []

        for metrics in all_metrics:
            risks = apply_all_rules(metrics, industry_avg)
            if risks:
                flagged_companies.append(
                    {
                        "metrics": metrics,
                        "risks": risks,
                        "needs_debate": any(
                            r.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
                            for r in risks
                        ),
                    }
                )

        flagged_companies.sort(
            key=lambda x: sum(
                r.risk_level.value if hasattr(r.risk_level, 'value') else 2 
                for r in x["risks"]
            ), reverse=True
        )

        return flagged_companies

    def investigate_company(self, metrics: dict, industry_avg: dict) -> dict:
        debate_result = self.debate_graph.run_debate(
            metrics["company_name"], metrics, industry_avg
        )

        return {
            "company": metrics["company_name"],
            "metrics": metrics,
            "debate_result": debate_result,
            "risk_level": debate_result.get("risk_level", "中"),
        }

    def generate_inquiry_letter(self, investigation_results: list) -> str:
        high_risk = [r for r in investigation_results if r["risk_level"] == "高"]

        if not high_risk:
            return "未发现需要监管问询的企业。"

        companies_text = "\n".join(
            [
                f"- {r['company']}：{r['debate_result'].get('verdict', '')}"
                for r in high_risk
            ]
        )

        prompt = f"""你是一个监管机构的文员，负责生成正式的监管问询函。

高风险企业列表：
{companies_text}

请生成一份正式的监管问询函，内容包括：
1. 监管机构名称和日期
2. 各企业的具体问题
3. 要求企业回应的期限和方式
4. 法律依据

请用正式的商业信函格式撰写。"""

        response = client.chat.completions.create(
            model="glm-4-flash", messages=[{"role": "user", "content": prompt}]
        )

        return response.choices[0].message.content
