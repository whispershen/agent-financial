# 科技企业运营诊断与风险监控系统

基于辩论式多智能体的财务风险分析系统，使用 Python Streamlit 构建。

## 快速启动

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 环境配置

在 `.env` 文件中设置智谱 AI API Key：

```
ZHIPU_API_KEY=your_api_key_here
```

## 主要功能

- **企业入口**: 上传年报 PDF，自动提取财务指标并进行风险分析
- **监管入口**: 批量扫描企业，触发风险规则检测，生成监管问询函
- **数据概览**: 查看已入库企业和行业平均指标

## 技术栈

- Streamlit - Web 框架
- ChromaDB - 向量数据库
- SQLite - 关系数据库
- 智谱 AI (GLM-4) - LLM 驱动辩论式智能体
