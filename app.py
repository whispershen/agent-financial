import streamlit as st
import os
import sqlite3
from data_extractor import (
    init_database,
    process_pdf_and_extract,
    get_all_metrics,
    get_company_metrics,
    get_industry_average,
    is_database_empty,
)
from rag_engine import RAGEngine
from agents import DebateGraph, SupervisorAgent
from risk_rules import apply_all_rules, RiskLevel
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="科技企业运营诊断与风险监控系统", layout="wide")

PDF_DIR = "C:\\Users\\wangy\\Desktop\\药企财报"
DB_PATH = "./financial_data.db"


def ensure_data_loaded():
    if is_database_empty():
        with st.spinner("首次运行，正在加载数据..."):
            init_database()
            rag = RAGEngine()
            if os.path.exists(PDF_DIR):
                for filename in os.listdir(PDF_DIR):
                    if filename.lower().endswith(".pdf"):
                        pdf_path = os.path.join(PDF_DIR, filename)
                        company_name = filename.replace(".pdf", "").strip()
                        try:
                            process_pdf_and_extract(pdf_path, company_name)
                            st.success(f"已处理: {company_name}")
                        except Exception as e:
                            st.error(f"处理 {filename} 失败: {e}")
            else:
                st.warning(f"预设数据目录不存在: {PDF_DIR}")
                st.info("请上传PDF文件进行分析")
    

def render_company_portal():
    st.header("企业高管入口 - 上传年报分析")

    uploaded_file = st.file_uploader("上传年报PDF", type=["pdf"])

    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("基准对比")
        industry_avg = get_industry_average()
        st.metric("行业平均研发增长率", f"{industry_avg.get('avg_rd_growth', 0):.1f}%")
        st.metric(
            "行业平均营收增长率", f"{industry_avg.get('avg_revenue_growth', 0):.1f}%"
        )
        st.metric("行业平均研发占营收比", f"{industry_avg.get('avg_rd_ratio', 0):.1f}%")

    with col2:
        if uploaded_file:
            with st.spinner("解析年报中..."):
                temp_path = f"temp_{uploaded_file.name}"
                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())

                try:
                    metrics = process_pdf_and_extract(temp_path, "临时上传企业")
                    os.remove(temp_path)

                    st.session_state["uploaded_metrics"] = metrics

                    st.subheader("提取的财务指标")
                    c1, c2, c3 = st.columns(3)
                    c1.metric("营收", f"{metrics.get('revenue', 0):.2f} 亿元")
                    c2.metric("净利润", f"{metrics.get('net_profit', 0):.2f} 亿元")
                    c3.metric("研发费用", f"{metrics.get('rd_expense', 0):.2f} 亿元")

                    c4, c5, c6 = st.columns(3)
                    c4.metric("研发增长", f"{metrics.get('rd_growth_rate', 0):.1f}%")
                    c5.metric(
                        "营收增长", f"{metrics.get('revenue_growth_rate', 0):.1f}%"
                    )
                    c6.metric(
                        "研发占营收比", f"{metrics.get('rd_to_revenue_ratio', 0):.1f}%"
                    )

                    rd_gap = metrics.get("rd_growth_rate", 0) - metrics.get(
                        "revenue_growth_rate", 0
                    )
                    if rd_gap > 20:
                        st.warning(
                            f"⚠️ 研发投入增速超出营收增速 {rd_gap:.1f} 个百分点，触发辩论分析"
                        )
                    else:
                        st.success("✅ 研发效率处于正常范围")

                except Exception as e:
                    st.error(f"解析失败: {e}")
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                    return

    if "uploaded_metrics" in st.session_state:
        st.divider()
        st.subheader("辩论式智能体诊断")

        if st.button("启动研发浪费检测辩论"):
            with st.spinner("多头 vs 空头 辩论中..."):
                debate_graph = DebateGraph()
                result = debate_graph.run_debate(
                    "临时上传企业", st.session_state["uploaded_metrics"], industry_avg
                )

                st.session_state["debate_result"] = result
                st.rerun()

        if "debate_result" in st.session_state:
            result = st.session_state["debate_result"]

            col_bull, col_bear = st.columns(2)

            with col_bull:
                st.success("**多头观点**")
                for msg in result["messages"]:
                    if msg["role"] == "多头":
                        st.info(msg["content"])

            with col_bear:
                st.error("**空头观点**")
                for msg in result["messages"]:
                    if msg["role"] == "空头":
                        st.warning(msg["content"])

            st.divider()

            col_verdict, col_level = st.columns(2)
            with col_verdict:
                st.subheader("最终裁决")
                st.write(result.get("verdict", ""))

            with col_level:
                st.subheader("风险等级")
                risk = result.get("risk_level", "中")
                if risk == "高":
                    st.error(f"🚨 {risk}风险")
                elif risk == "中":
                    st.warning(f"⚠️ {risk}风险")
                else:
                    st.success(f"✅ {risk}风险")


def render_regulator_portal():
    st.header("监管机构入口 - 主动巡查")

    if st.button("🔍 一键扫描所有企业", type="primary"):
        with st.spinner("监管智能体正在巡查..."):
            all_metrics = get_all_metrics()
            industry_avg = get_industry_average()

            supervisor = SupervisorAgent()
            flagged = supervisor.scan_all_companies(all_metrics, industry_avg)

            st.session_state["flagged_companies"] = flagged

            if flagged:
                st.warning(f"发现 {len(flagged)} 家存在风险的企业")
            else:
                st.success("未发现明显风险企业")

    if "flagged_companies" in st.session_state:
        flagged = st.session_state["flagged_companies"]

        st.subheader("高风险企业排行榜")

        for i, item in enumerate(flagged[:10]):
            metrics = item["metrics"]
            risks = item["risks"]

            with st.expander(
                f"#{i + 1} {metrics['company_name']} - 触发 {len(risks)} 条规则"
            ):
                col1, col2 = st.columns([3, 1])

                with col1:
                    for risk in risks:
                        color = (
                            "🔴"
                            if risk.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
                            else "🟡"
                        )
                        st.write(f"{color} **{risk.rule_name}**：{risk.description}")
                        st.caption(f"证据：{risk.evidence}")

                with col2:
                    score = sum(r.risk_level.value for r in risks)
                    if score >= RiskLevel.HIGH.value:
                        st.error("高风险")
                    else:
                        st.warning("中风险")

                if item["needs_debate"]:
                    if st.button(f"启动深度辩论分析", key=f"debate_{i}"):
                        with st.spinner("多头 vs 空头 辩论中..."):
                            investigation = supervisor.investigate_company(
                                metrics, industry_avg
                            )
                            st.session_state[f"investigation_{i}"] = investigation
                            st.rerun()

                if f"investigation_{i}" in st.session_state:
                    inv = st.session_state[f"investigation_{i}"]
                    result = inv["debate_result"]

                    st.divider()
                    st.write("**辩论过程：**")

                    debate_cols = st.columns(2)
                    with debate_cols[0]:
                        st.success("多头：")
                        for msg in result["messages"]:
                            if msg["role"] == "多头":
                                st.write(msg["content"])

                    with debate_cols[1]:
                        st.error("空头：")
                        for msg in result["messages"]:
                            if msg["role"] == "空头":
                                st.write(msg["content"])

                    st.divider()
                    st.write(f"**裁判结论**：{result.get('verdict', '')}")
                    st.write(f"**风险等级**：{result.get('risk_level', '中')}")

    if "flagged_companies" in st.session_state and any(
        item["needs_debate"] for item in st.session_state["flagged_companies"]
    ):
        st.divider()
        st.subheader("生成监管问询函")

        if st.button("📄 生成正式问询函"):
            with st.spinner("生成问询函中..."):
                investigated = [
                    st.session_state[f"investigation_{i}"]
                    for i in range(len(st.session_state["flagged_companies"]))
                    if f"investigation_{i}" in st.session_state
                ]

                if investigated:
                    supervisor = SupervisorAgent()
                    letter = supervisor.generate_inquiry_letter(investigated)
                    st.session_state["inquiry_letter"] = letter
                    st.rerun()

        if "inquiry_letter" in st.session_state:
            st.text_area("监管问询函", st.session_state["inquiry_letter"], height=400)

            st.download_button(
                "下载问询函",
                st.session_state["inquiry_letter"],
                file_name="监管问询函.txt",
            )


def render_data_viewer():
    st.header("数据库概览")

    metrics = get_all_metrics()
    industry_avg = get_industry_average()

    st.subheader("行业平均指标")
    avg_col1, avg_col2, avg_col3 = st.columns(3)
    avg_col1.metric("平均营收", f"{industry_avg.get('avg_revenue', 0):.2f} 亿元")
    avg_col2.metric("平均研发费用", f"{industry_avg.get('avg_rd', 0):.2f} 亿元")
    avg_col3.metric("平均研发占营收比", f"{industry_avg.get('avg_rd_ratio', 0):.1f}%")

    st.subheader(f"已入库企业 ({len(metrics)} 家)")

    if metrics:
        import pandas as pd

        df = pd.DataFrame(metrics)
        display_cols = [
            "company_name",
            "revenue",
            "net_profit",
            "rd_expense",
            "rd_growth_rate",
            "revenue_growth_rate",
            "report_year",
        ]
        df = df[[c for c in display_cols if c in df.columns]]
        df = df.rename(
            columns={
                "company_name": "公司名",
                "revenue": "营收(亿)",
                "net_profit": "净利润(亿)",
                "rd_expense": "研发费用(亿)",
                "rd_growth_rate": "研发增长(%)",
                "revenue_growth_rate": "营收增长(%)",
                "report_year": "年份",
            }
        )
        st.dataframe(df, use_container_width=True)
    else:
        st.info("数据库为空，请先上传PDF文件")


def main():
    st.title("🏢 科技企业运营诊断与风险监控系统")
    st.caption("基于辩论式多智能体的财务风险分析系统")

    ensure_data_loaded()

    st.sidebar.title("功能导航")
    page = st.sidebar.radio("选择功能", ["🏢 企业入口", "🔒 监管入口", "📊 数据概览"])

    if page == "🏢 企业入口":
        render_company_portal()
    elif page == "🔒 监管入口":
        render_regulator_portal()
    else:
        render_data_viewer()

    with st.sidebar.expander("系统说明"):
        st.write("""
        **RAG工作流：**
        1. PDF解析 → 存入ChromaDB
        2. LLM提取字段 → 存入SQLite
        3. 分析时读取上下文
        
        **辩论式智能体：**
        - 多头：寻找有利证据辩护
        - 空头：提出质疑证据
        - 裁判：综合判断给出结论
        """)


if __name__ == "__main__":
    main()
