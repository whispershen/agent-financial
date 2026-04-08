import sqlite3
import json
import os
import re
from typing import List, Dict, Any, Optional
from openai import OpenAI
from rag_engine import RAGEngine
from dotenv import load_dotenv

load_dotenv()

ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY")
if not ZHIPU_API_KEY:
    raise ValueError("请设置环境变量 ZHIPU_API_KEY")

client = OpenAI(api_key=ZHIPU_API_KEY, base_url="https://open.bigmodel.cn/api/paas/v4")

DB_PATH = "./financial_data.db"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS financial_metrics")
    cursor.execute("DROP TABLE IF EXISTS companies")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            stock_code TEXT,
            industry TEXT DEFAULT '软件和信息技术服务业',
            description TEXT,
            report_period TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            report_year INTEGER,
            report_type TEXT,
            revenue REAL,
            operating_cost REAL,
            net_profit REAL,
            cash_flow REAL,
            total_assets REAL,
            total_liabilities REAL,
            equity REAL,
            rd_expense REAL,
            rd_employees INTEGER,
            employee_count INTEGER,
            patents INTEGER,
            rd_growth_rate REAL,
            revenue_growth_rate REAL,
            profit_margin REAL,
            rd_to_revenue_ratio REAL,
            cash_to_debt_ratio REAL,
            liability_ratio REAL,
            roe REAL,
            asset_turnover REAL,
            raw_text TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def extract_company_info(filename: str) -> Dict[str, str]:
    """从文件名提取公司名称、年份、报告类型"""
    name = filename.replace(".pdf", "").strip()
    match = re.search(r'：(\d{4})年(年度|三季|半年|一季)', name)
    if match:
        year = int(match.group(1))
        period_text = match.group(2)
        if period_text == "年度":
            report_type = "年度报告"
        elif period_text == "三季":
            report_type = "三季度报告"
        elif period_text == "半年":
            report_type = "半年报告"
        elif period_text == "一季":
            report_type = "一季度报告"
        else:
            report_type = "年度报告"
        company_name = name.split("：")[0].strip()
    else:
        year = 2025
        report_type = "年度报告"
        company_name = name

    return {
        "company_name": company_name,
        "report_year": year,
        "report_type": report_type
    }


def extract_metrics_with_llm(
    chunks: List[Dict], company_name: str, report_year: int = 2025, report_type: str = "年度报告"
) -> Dict[str, Any]:
    context = "\n\n".join(
        [f"[Chunk {i + 1}]: {c['text'][:800]}" for i, c in enumerate(chunks[:15])]
    )

    prompt = f"""你是一个专业的财务分析师。请从以下财务年报文本中提取关键财务指标。

公司名称: {company_name}
报告年份: {report_year}
报告类型: {report_type}

文本内容:
{context}

请以JSON格式返回以下所有字段（如果找不到数据则返回null）。请尽量提取准确数值：
{{
    "revenue": 营业收入（单位：亿元，精确到小数点后2位）,
    "operating_cost": 营业成本（单位：亿元）,
    "net_profit": 净利润（单位：亿元，可能需要从利润表计算）,
    "cash_flow": 经营性现金流（单位：亿元）,
    "total_assets": 总资产（单位：亿元）,
    "total_liabilities": 总负债（单位：亿元）,
    "equity": 股东权益/净资产（单位：亿元）,
    "rd_expense": 研发费用（单位：亿元）,
    "rd_employees": 研发人员数量（人）,
    "employee_count": 员工总数（人）,
    "patents": 有效专利数量（个）,
    "rd_growth_rate": 研发费用同比增长（百分比，如20.5表示20.5%）,
    "revenue_growth_rate": 营业收入同比增长（百分比）,
    "profit_margin": 净利润率（百分比）,
    "rd_to_revenue_ratio": 研发费用占营业收入比例（百分比）,
    "cash_to_debt_ratio": 现金短债比（现金/短期有息负债）,
    "liability_ratio": 资产负债率（总负债/总资产*100，百分比）,
    "roe": 净资产收益率（净利润/股东权益*100，百分比）,
    "asset_turnover": 资产周转率（营业收入/总资产，次数）
}}

只返回JSON格式数据，不要任何其他文字。"""

    try:
        response = client.chat.completions.create(
            model="glm-4-flash",
            messages=[
                {"role": "system", "content": "你是一个专业的财务分析师，擅长从年报中提取和分析财务数据。"},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
        )

        result_text = response.choices[0].message.content.strip()
        if result_text.startswith("```json"):
            result_text = result_text[7:]
        if result_text.startswith("```"):
            result_text = result_text[3:]
        if result_text.endswith("```"):
            result_text = result_text[:-3]

        metrics = json.loads(result_text.strip())
        metrics["company_name"] = company_name
        metrics["report_year"] = report_year
        metrics["report_type"] = report_type
        return metrics

    except json.JSONDecodeError as e:
        print(f"JSON解析错误: {e}, 原始内容: {result_text[:200]}")
        return create_empty_metrics(company_name, report_year, report_type)
    except Exception as e:
        print(f"LLM extraction error: {e}")
        return create_empty_metrics(company_name, report_year, report_type)


def create_empty_metrics(company_name: str, report_year: int, report_type: str) -> Dict[str, Any]:
    return {
        "company_name": company_name,
        "report_year": report_year,
        "report_type": report_type,
        "revenue": None,
        "operating_cost": None,
        "net_profit": None,
        "cash_flow": None,
        "total_assets": None,
        "total_liabilities": None,
        "equity": None,
        "rd_expense": None,
        "rd_employees": None,
        "employee_count": None,
        "patents": None,
        "rd_growth_rate": None,
        "revenue_growth_rate": None,
        "profit_margin": None,
        "rd_to_revenue_ratio": None,
        "cash_to_debt_ratio": None,
        "liability_ratio": None,
        "roe": None,
        "asset_turnover": None,
    }


def save_metrics(metrics: Dict[str, Any]) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO financial_metrics (
            company_name, report_year, report_type,
            revenue, operating_cost, net_profit, cash_flow,
            total_assets, total_liabilities, equity,
            rd_expense, rd_employees, employee_count, patents,
            rd_growth_rate, revenue_growth_rate,
            profit_margin, rd_to_revenue_ratio, cash_to_debt_ratio,
            liability_ratio, roe, asset_turnover
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (
            metrics.get("company_name"),
            metrics.get("report_year", 2025),
            metrics.get("report_type", "年度报告"),
            metrics.get("revenue"),
            metrics.get("operating_cost"),
            metrics.get("net_profit"),
            metrics.get("cash_flow"),
            metrics.get("total_assets"),
            metrics.get("total_liabilities"),
            metrics.get("equity"),
            metrics.get("rd_expense"),
            metrics.get("rd_employees"),
            metrics.get("employee_count"),
            metrics.get("patents"),
            metrics.get("rd_growth_rate"),
            metrics.get("revenue_growth_rate"),
            metrics.get("profit_margin"),
            metrics.get("rd_to_revenue_ratio"),
            metrics.get("cash_to_debt_ratio"),
            metrics.get("liability_ratio"),
            metrics.get("roe"),
            metrics.get("asset_turnover"),
        ),
    )

    cursor.execute(
        """
        INSERT OR REPLACE INTO companies (name, industry, report_period)
        VALUES (?, ?, ?)
    """,
        (metrics.get("company_name"), "软件和信息技术服务业", metrics.get("report_type"))
    )

    conn.commit()
    record_id = cursor.lastrowid
    conn.close()

    return record_id


def get_company_metrics(company_name: str) -> Optional[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT * FROM financial_metrics
        WHERE company_name = ?
        ORDER BY report_year DESC
        LIMIT 1
    """,
        (company_name,),
    )

    row = cursor.fetchone()
    conn.close()

    if row:
        return dict(row)
    return None


def get_all_metrics() -> List[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM financial_metrics ORDER BY company_name, report_year DESC"
    )
    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_all_companies() -> List[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM companies ORDER BY name")
    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_industry_average() -> Dict[str, float]:
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            AVG(revenue) as avg_revenue,
            AVG(operating_cost) as avg_operating_cost,
            AVG(net_profit) as avg_net_profit,
            AVG(cash_flow) as avg_cash_flow,
            AVG(total_assets) as avg_total_assets,
            AVG(total_liabilities) as avg_total_liabilities,
            AVG(equity) as avg_equity,
            AVG(rd_expense) as avg_rd,
            AVG(rd_growth_rate) as avg_rd_growth,
            AVG(revenue_growth_rate) as avg_revenue_growth,
            AVG(profit_margin) as avg_profit_margin,
            AVG(rd_to_revenue_ratio) as avg_rd_ratio,
            AVG(cash_to_debt_ratio) as avg_cash_debt,
            AVG(liability_ratio) as avg_liability_ratio,
            AVG(roe) as avg_roe,
            AVG(asset_turnover) as avg_asset_turnover,
            COUNT(*) as company_count
        FROM financial_metrics
        WHERE revenue IS NOT NULL
    """)

    row = cursor.fetchone()
    conn.close()

    if row:
        return dict(row)
    return {}


def process_pdf_and_extract(pdf_path: str, company_name: str = None, report_year: int = 2025, report_type: str = "年度报告") -> Dict:
    rag = RAGEngine()

    chunks = rag.extract_text_from_pdf(pdf_path)
    rag.ingest_chunks(chunks, company_name or company_name)

    metrics = extract_metrics_with_llm(chunks, company_name, report_year, report_type)
    save_metrics(metrics)

    return metrics


def is_database_empty() -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM financial_metrics")
    count = cursor.fetchone()[0]
    conn.close()
    return count == 0


def clear_all_data():
    """清空所有数据"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM financial_metrics")
    cursor.execute("DELETE FROM companies")
    conn.commit()
    conn.close()
    print("已清空所有数据")


if __name__ == "__main__":
    init_database()
    print("Database initialized successfully")
    print(f"Database path: {DB_PATH}")
