#!/usr/bin/env python3
"""
批量导入药企财报PDF到数据库
处理路径: /mnt/c/Users/wangy/Desktop/药企财报/
"""

import os
import sys
import glob
import shutil
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_extractor import (
    init_database,
    clear_all_data,
    extract_company_info,
    process_pdf_and_extract,
    is_database_empty,
    get_db_connection
)
from rag_engine import RAGEngine

load_dotenv()

PDF_DIR = "/mnt/c/Users/wangy/Desktop/药企财报"
CHROMA_DB_DIR = "./chroma_db"


def clear_chroma_db():
    """清空ChromaDB向量数据库"""
    if os.path.exists(CHROMA_DB_DIR):
        shutil.rmtree(CHROMA_DB_DIR)
        print(f"已清空ChromaDB目录: {CHROMA_DB_DIR}")
    os.makedirs(CHROMA_DB_DIR, exist_ok=True)
    print("已重新初始化ChromaDB")


def get_pdf_files():
    """获取所有PDF文件"""
    pattern = os.path.join(PDF_DIR, "*.pdf")
    files = glob.glob(pattern)
    return sorted(files)


def batch_import():
    """批量导入所有药企财报"""
    print("=" * 60)
    print("药企财报批量导入工具")
    print("=" * 60)
    
    if not os.path.exists(PDF_DIR):
        print(f"错误: PDF目录不存在: {PDF_DIR}")
        print("请确保路径正确: /mnt/c/Users/wangy/Desktop/药企财报/")
        return False
    
    pdf_files = get_pdf_files()
    if not pdf_files:
        print(f"错误: 目录下没有PDF文件: {PDF_DIR}")
        return False
    
    print(f"\n找到 {len(pdf_files)} 份PDF文件:")
    for f in pdf_files:
        print(f"  - {os.path.basename(f)}")
    
    print("\n初始化数据库...")
    init_database()
    clear_all_data()
    
    print("\n清空并重新初始化向量数据库...")
    clear_chroma_db()
    
    print("\n开始处理PDF文件...")
    print("-" * 60)
    
    success_count = 0
    fail_count = 0
    
    for i, pdf_path in enumerate(pdf_files, 1):
        filename = os.path.basename(pdf_path)
        company_info = extract_company_info(filename)
        company_name = company_info["company_name"]
        report_year = company_info["report_year"]
        report_type = company_info["report_type"]
        
        print(f"\n[{i}/{len(pdf_files)}] 正在处理: {company_name}")
        print(f"    报告类型: {report_type}, 年份: {report_year}")
        
        try:
            metrics = process_pdf_and_extract(
                pdf_path,
                company_name=company_name,
                report_year=report_year,
                report_type=report_type
            )
            
            if metrics.get("revenue"):
                print(f"    ✓ 提取成功!")
                print(f"      营业收入: {metrics.get('revenue', 'N/A')}亿元")
                print(f"      净利润: {metrics.get('net_profit', 'N/A')}亿元")
                print(f"      研发费用: {metrics.get('rd_expense', 'N/A')}亿元")
                success_count += 1
            else:
                print(f"    ⚠ 部分数据提取失败，财务指标可能不完整")
                success_count += 1
                
        except Exception as e:
            print(f"    ✗ 处理失败: {str(e)}")
            fail_count += 1
    
    print("\n" + "=" * 60)
    print("导入完成!")
    print(f"成功: {success_count} 份")
    print(f"失败: {fail_count} 份")
    print("=" * 60)
    
    if success_count > 0:
        print("\n数据库验证:")
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM companies")
        company_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM financial_metrics")
        metrics_count = cursor.fetchone()[0]
        cursor.execute("SELECT company_name, revenue, net_profit, rd_expense FROM financial_metrics")
        rows = cursor.fetchall()
        conn.close()
        
        print(f"公司数量: {company_count}")
        print(f"财务记录数: {metrics_count}")
        print("\n公司财务数据概览:")
        print("-" * 80)
        print(f"{'公司名称':<20} {'营业收入':<12} {'净利润':<12} {'研发费用':<10}")
        print("-" * 80)
        for row in rows:
            revenue = f"{row[1]:.2f}亿" if row[1] else "N/A"
            profit = f"{row[2]:.2f}亿" if row[2] else "N/A"
            rd = f"{row[3]:.2f}亿" if row[3] else "N/A"
            print(f"{row[0]:<20} {revenue:<12} {profit:<12} {rd:<10}")
        print("-" * 80)
    
    return success_count > 0


if __name__ == "__main__":
    print(f"PDF目录: {PDF_DIR}")
    print()
    
    success = batch_import()
    
    if success:
        print("\n✓ 所有PDF文件处理完成，可以启动应用了!")
        sys.exit(0)
    else:
        print("\n✗ 处理过程中有错误，请检查日志")
        sys.exit(1)
