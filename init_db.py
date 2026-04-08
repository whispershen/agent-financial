from data_extractor import init_database, get_db_connection
from dotenv import load_dotenv

load_dotenv()


def insert_sample_data():
    init_database()
    conn = get_db_connection()
    cursor = conn.cursor()

    sample_companies = [
        {
            "company_name": "科技创新股份有限公司",
            "revenue": 125.8,
            "net_profit": 18.5,
            "cash_flow": 15.2,
            "rd_expense": 28.6,
            "employee_count": 3500,
            "rd_growth_rate": 45.2,
            "revenue_growth_rate": 22.8,
            "profit_margin": 14.7,
            "rd_to_revenue_ratio": 22.7,
            "cash_to_debt_ratio": 1.8,
            "report_year": 2024,
        },
        {
            "company_name": "智能制造集团",
            "revenue": 286.5,
            "net_profit": 35.2,
            "cash_flow": 28.5,
            "rd_expense": 42.8,
            "employee_count": 8200,
            "rd_growth_rate": 52.3,
            "revenue_growth_rate": 18.6,
            "profit_margin": 12.3,
            "rd_to_revenue_ratio": 14.9,
            "cash_to_debt_ratio": 1.5,
            "report_year": 2024,
        },
        {
            "company_name": "新能源科技公司",
            "revenue": 156.3,
            "net_profit": 12.8,
            "cash_flow": -5.2,
            "rd_expense": 38.5,
            "employee_count": 4200,
            "rd_growth_rate": 68.5,
            "revenue_growth_rate": 15.2,
            "profit_margin": 8.2,
            "rd_to_revenue_ratio": 24.6,
            "cash_to_debt_ratio": 0.6,
            "report_year": 2024,
        },
        {
            "company_name": "生物医药企业",
            "revenue": 68.5,
            "net_profit": 8.5,
            "cash_flow": 6.2,
            "rd_expense": 15.8,
            "employee_count": 1800,
            "rd_growth_rate": 38.6,
            "revenue_growth_rate": 25.8,
            "profit_margin": 12.4,
            "rd_to_revenue_ratio": 23.1,
            "cash_to_debt_ratio": 2.1,
            "report_year": 2024,
        },
        {
            "company_name": "互联网服务平台",
            "revenue": 425.8,
            "net_profit": 52.6,
            "cash_flow": 58.2,
            "rd_expense": 65.8,
            "employee_count": 12500,
            "rd_growth_rate": 32.5,
            "revenue_growth_rate": 28.5,
            "profit_margin": 12.4,
            "rd_to_revenue_ratio": 15.5,
            "cash_to_debt_ratio": 2.8,
            "report_year": 2024,
        },
        {
            "company_name": "半导体科技有限公司",
            "revenue": 95.2,
            "net_profit": 6.8,
            "cash_flow": -8.5,
            "rd_expense": 35.2,
            "employee_count": 2800,
            "rd_growth_rate": 85.6,
            "revenue_growth_rate": 12.5,
            "profit_margin": 7.1,
            "rd_to_revenue_ratio": 37.0,
            "cash_to_debt_ratio": 0.4,
            "report_year": 2024,
        },
        {
            "company_name": "高端装备制造公司",
            "revenue": 186.5,
            "net_profit": 22.5,
            "cash_flow": 18.5,
            "rd_expense": 28.5,
            "employee_count": 5600,
            "rd_growth_rate": 28.5,
            "revenue_growth_rate": 18.5,
            "profit_margin": 12.1,
            "rd_to_revenue_ratio": 15.3,
            "cash_to_debt_ratio": 1.6,
            "report_year": 2024,
        },
        {
            "company_name": "云计算服务商",
            "revenue": 225.8,
            "net_profit": 28.5,
            "cash_flow": 32.5,
            "rd_expense": 38.5,
            "employee_count": 6800,
            "rd_growth_rate": 35.8,
            "revenue_growth_rate": 32.5,
            "profit_margin": 12.6,
            "rd_to_revenue_ratio": 17.1,
            "cash_to_debt_ratio": 2.2,
            "report_year": 2024,
        },
    ]

    for company in sample_companies:
        cursor.execute("""
            INSERT INTO companies (name, industry, description)
            VALUES (?, ?, ?)
        """, (company["company_name"], "科技", "样本企业"))
        
        cursor.execute("""
            INSERT INTO financial_metrics (
                company_name, revenue, net_profit, cash_flow, rd_expense,
                employee_count, rd_growth_rate, revenue_growth_rate,
                profit_margin, rd_to_revenue_ratio, cash_to_debt_ratio, report_year
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            company["company_name"],
            company["revenue"],
            company["net_profit"],
            company["cash_flow"],
            company["rd_expense"],
            company["employee_count"],
            company["rd_growth_rate"],
            company["revenue_growth_rate"],
            company["profit_margin"],
            company["rd_to_revenue_ratio"],
            company["cash_to_debt_ratio"],
            company["report_year"],
        ))

    conn.commit()
    conn.close()
    print(f"成功插入 {len(sample_companies)} 家企业的示例数据！")


if __name__ == "__main__":
    insert_sample_data()
