#!/usr/bin/env python3
"""
从 JSON 文件导入公司财务数据到数据库
用法: python import_from_json.py
"""

import os
import sys
import json
import sqlite3
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

DB_PATH = "./financial_data.db"
JSON_PATH = "./data/company_data.json"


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
            industry TEXT,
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
            net_profit REAL,
            gross_profit_margin REAL,
            total_assets REAL,
            total_liabilities REAL,
            equity REAL,
            cash_flow REAL,
            rd_expense REAL,
            rd_expense_ratio REAL,
            roe REAL,
            liabilities_ratio REAL,
            main_business TEXT,
            business_segments TEXT,
            major_risks TEXT,
            management_outlook TEXT,
            revenue_yoy REAL,
            net_profit_yoy REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()
    print("数据库表已初始化")


def import_from_json():
    if not os.path.exists(JSON_PATH):
        print(f"错误: JSON文件不存在: {JSON_PATH}")
        return False
    
    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    companies = data.get('companies', [])
    if not companies:
        print("错误: JSON文件中没有公司数据")
        return False
    
    print(f"找到 {len(companies)} 家公司数据")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    success_count = 0
    for company in companies:
        try:
            name = company.get('company_name')
            if not name:
                print("跳过: 公司名称为空")
                continue
            
            financial = company.get('financial_highlights', {})
            rd = company.get('rd_expense', {})
            risks = company.get('major_risks', [])
            outlook = company.get('management_outlook', '')
            segments = company.get('business_segments', [])
            
            cursor.execute("""
                INSERT OR REPLACE INTO companies (name, stock_code, industry, description, report_period)
                VALUES (?, ?, ?, ?, ?)
            """, (
                name,
                company.get('stock_code', ''),
                company.get('industry', ''),
                company.get('main_business', ''),
                company.get('report_type', '')
            ))
            
            cursor.execute("""
                INSERT INTO financial_metrics (
                    company_name, report_year, report_type,
                    revenue, net_profit, gross_profit_margin,
                    total_assets, total_liabilities, equity, cash_flow,
                    rd_expense, rd_expense_ratio,
                    roe, liabilities_ratio,
                    main_business, business_segments, major_risks, management_outlook,
                    revenue_yoy, net_profit_yoy
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                name,
                company.get('report_year', 2025),
                company.get('report_type', ''),
                financial.get('revenue', {}).get('value'),
                financial.get('net_profit', {}).get('value'),
                financial.get('gross_profit_margin', {}).get('value'),
                financial.get('total_assets', {}).get('value'),
                financial.get('total_liabilities', {}).get('value'),
                financial.get('equity', {}).get('value'),
                financial.get('cash_flow', {}).get('value'),
                rd.get('value'),
                rd.get('ratio'),
                financial.get('roe', {}).get('value'),
                company.get('liabilities_ratio', {}).get('value'),
                company.get('main_business', ''),
                json.dumps(segments, ensure_ascii=False) if segments else '',
                json.dumps(risks, ensure_ascii=False) if risks else '',
                outlook,
                financial.get('revenue', {}).get('yoy'),
                financial.get('net_profit', {}).get('yoy')
            ))
            
            success_count += 1
            print(f"  ✓ {name}")
            
        except Exception as e:
            print(f"  ✗ {company.get('company_name', '未知')} - 错误: {e}")
    
    conn.commit()
    conn.close()
    
    return success_count


def verify_data():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) as count FROM companies")
    company_count = cursor.fetchone()['count']
    
    cursor.execute("SELECT COUNT(*) as count FROM financial_metrics")
    metrics_count = cursor.fetchone()['count']
    
    print(f"\n{'='*60}")
    print("数据库验证结果")
    print(f"{'='*60}")
    print(f"公司数量: {company_count}")
    print(f"财务记录数: {metrics_count}")
    
    cursor.execute("""
        SELECT company_name, revenue, net_profit, rd_expense, rd_expense_ratio, roe, liabilities_ratio
        FROM financial_metrics
        ORDER BY revenue DESC
    """)
    rows = cursor.fetchall()
    
    if rows:
        print(f"\n{'='*60}")
        print("公司财务数据概览")
        print(f"{'='*60}")
        print(f"{'公司名称':<20} {'营收(亿)':<10} {'净利(亿)':<10} {'研发费':<8} {'研发占比':<8} {'ROE':<6} {'负债率':<6}")
        print(f"{'-'*60}")
        
        for row in rows:
            revenue = f"{row['revenue']:.2f}" if row['revenue'] else "N/A"
            profit = f"{row['net_profit']:.2f}" if row['net_profit'] else "N/A"
            rd = f"{row['rd_expense']:.2f}" if row['rd_expense'] else "N/A"
            rd_ratio = f"{row['rd_expense_ratio']:.2f}%" if row['rd_expense_ratio'] else "N/A"
            roe = f"{row['roe']:.2f}%" if row['roe'] else "N/A"
            liab = f"{row['liabilities_ratio']:.2f}%" if row['liabilities_ratio'] else "N/A"
            print(f"{row['company_name']:<20} {revenue:<10} {profit:<10} {rd:<8} {rd_ratio:<8} {roe:<6} {liab:<6}")
    
    conn.close()


if __name__ == "__main__":
    print(f"JSON文件: {JSON_PATH}")
    print(f"数据库文件: {DB_PATH}")
    print()
    
    print("步骤1: 初始化数据库表...")
    init_database()
    
    print("\n步骤2: 从JSON导入数据...")
    count = import_from_json()
    
    if count > 0:
        print(f"\n成功导入 {count} 家公司数据")
        verify_data()
        print("\n✓ 数据导入完成!")
    else:
        print("\n✗ 数据导入失败")
        sys.exit(1)
