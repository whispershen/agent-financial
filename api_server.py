from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
import tempfile
import os
import requests
import traceback

from data_extractor import (
    init_database,
    process_pdf_and_extract,
    get_all_metrics,
    get_company_metrics,
    get_industry_average,
    get_all_companies,
)
from debate_agent import DebateAgent, RouterAgent, BullAgent, BearAgent, JudgeAgent, DataAgent
from tools.zhipu_client import call_zhipu, call_zhipu_messages
from auth import (
    create_user, verify_user, create_access_token, decode_token, 
    get_user_by_id, init_auth_database, check_username_exists
)
from dotenv import load_dotenv

load_dotenv()

OLLAMA_URL = "http://localhost:11434"
VECTOR_STORE_DIR = "./vector_store"

import chromadb
from chromadb.utils import embedding_functions

ollama_ef = embedding_functions.OllamaEmbeddingFunction(
    model_name="bge-m3",
    url=f"{OLLAMA_URL}/api/embeddings"
)

debate_agent = None

def get_debate_agent():
    global debate_agent
    if debate_agent is None:
        debate_agent = DebateAgent()
    return debate_agent


def get_embedding(text: str) -> list:
    """获取文本embedding"""
    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": "bge-m3", "prompt": text},
        timeout=60
    )
    if response.status_code == 200:
        return response.json()["embedding"]
    else:
        raise Exception(f"Embedding API错误: {response.status_code}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    init_auth_database()
    yield

app = FastAPI(title="Financial Agent API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:8000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def get_current_user(authorization: str = Header(None)) -> Dict[str, Any]:
    if not authorization:
        raise HTTPException(status_code=401, detail="未授权，请先登录")
    
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="无效的认证格式")
    
    token = authorization[7:]
    payload = decode_token(token)
    
    if not payload:
        raise HTTPException(status_code=401, detail="Token已过期，请重新登录")
    
    user = get_user_by_id(payload.get("user_id"))
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    
    return user

class RiskScanResponse(BaseModel):
    company: str
    risk_level: str
    rules_triggered: List[Dict[str, Any]]
    metrics: Dict[str, Any]
    inquiry_letter: Optional[str] = None

class RdWasteAnalysis(BaseModel):
    score: float
    waste_judgment: str
    suggestion: str
    debate_log: List[Dict[str, str]]
    risk_level: str
    verdict: str

class BenchmarkAnalysis(BaseModel):
    radar_data: Dict[str, float]
    advantages: List[str]
    disadvantages: List[str]
    suggestions: List[str]

class RagQueryResponse(BaseModel):
    answer: str
    answer_type: str
    sources: List[Dict[str, Any]]
    metadata: Optional[Dict[str, Any]] = None

class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    password: str
    role: str
    full_name: Optional[str] = None
    company_name: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]

class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    full_name: Optional[str]
    company_name: Optional[str]

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "Financial Agent API is running"}


@app.post("/api/auth/register", response_model=TokenResponse)
async def register(request: RegisterRequest):
    if request.role not in ['enterprise', 'regulator']:
        raise HTTPException(status_code=400, detail="角色必须是 'enterprise' 或 'regulator'")
    
    if check_username_exists(request.username):
        raise HTTPException(status_code=400, detail="用户名已存在")
    
    try:
        user = create_user(
            username=request.username,
            password=request.password,
            role=request.role,
            full_name=request.full_name,
            company_name=request.company_name
        )
        
        access_token = create_access_token({"user_id": user["id"], "username": user["username"]})
        
        return TokenResponse(
            access_token=access_token,
            user=user
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/auth/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    user = verify_user(request.username, request.password)
    
    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    access_token = create_access_token({"user_id": user["id"], "username": user["username"]})
    
    return TokenResponse(
        access_token=access_token,
        user=user
    )


@app.get("/api/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user: Dict = Depends(get_current_user)):
    return UserResponse(**current_user)

@app.post("/api/risk-scan", response_model=List[RiskScanResponse])
async def risk_scan():
    try:
        all_metrics = get_all_metrics()
        industry_avg = get_industry_average()
        supervisor = SupervisorAgent()
        flagged = supervisor.scan_all_companies(all_metrics, industry_avg)

        results = []
        for item in flagged:
            risks = []
            for r in item["risks"]:
                risks.append({
                    "rule_name": r.rule_name,
                    "risk_level": r.risk_level.label if hasattr(r.risk_level, 'label') else str(r.risk_level),
                    "description": r.description,
                    "evidence": r.evidence,
                })

            results.append(RiskScanResponse(
                company=item["metrics"].get("company_name", "Unknown"),
                risk_level="高" if item["needs_debate"] else "中",
                rules_triggered=risks,
                metrics=item["metrics"],
                inquiry_letter=None
            ))

        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analyze/rd-waste", response_model=RdWasteAnalysis)
async def analyze_rd_waste(file: UploadFile = File(...)):
    try:
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")

        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        try:
            metrics = process_pdf_and_extract(tmp_path, "临时企业")
            industry_avg = get_industry_average()

            debate_graph = DebateGraph()
            result = debate_graph.run_debate("临时企业", metrics, industry_avg)

            messages = result.get("messages", [])
            debate_log = [{"role": m.get("role", ""), "content": m.get("content", "")} for m in messages]

            waste_gap = metrics.get("rd_growth_rate", 0) - metrics.get("revenue_growth_rate", 0)
            score = min(100, max(0, waste_gap * 2))

            if score >= 60:
                judgment = "高风险 - 研发投入严重超出营收增长"
            elif score >= 30:
                judgment = "中风险 - 研发效率有待提升"
            else:
                judgment = "低风险 - 研发投入与营收增长匹配"

            return RdWasteAnalysis(
                score=score,
                waste_judgment=judgment,
                suggestion=result.get("verdict", "建议持续监控研发效率"),
                debate_log=debate_log,
                risk_level=result.get("risk_level", "中"),
                verdict=result.get("verdict", "")
            )
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analyze/benchmark", response_model=BenchmarkAnalysis)
async def analyze_benchmark(file: UploadFile = File(...)):
    try:
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")

        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        try:
            metrics = process_pdf_and_extract(tmp_path, "对标企业")
            industry_avg = get_industry_average()

            radar_data = {
                "研发增长率": min(100, max(0, metrics.get("rd_growth_rate", 0))),
                "营收增长率": min(100, max(0, metrics.get("revenue_growth_rate", 0))),
                "利润率": min(100, max(0, metrics.get("profit_margin", 0) * 5)),
                "研发效率": min(100, max(0, metrics.get("revenue_growth_rate", 0) / max(metrics.get("rd_growth_rate", 1), 1) * 50)),
                "现金健康": min(100, max(0, (metrics.get("cash_flow", 0) / max(metrics.get("net_profit", 1), 1)) * 50 + 50)),
            }

            advantages = []
            disadvantages = []

            if metrics.get("rd_growth_rate", 0) > industry_avg.get("avg_rd_growth", 0):
                advantages.append("研发投入增长领先行业")
            else:
                disadvantages.append("研发投入增长低于行业平均")

            if metrics.get("revenue_growth_rate", 0) > industry_avg.get("avg_revenue_growth", 0):
                advantages.append("营收增长表现优于行业")
            else:
                disadvantages.append("营收增长低于行业水平")

            if metrics.get("profit_margin", 0) > 15:
                advantages.append("利润率保持较高水平")
            else:
                disadvantages.append("利润率有待提升")

            cash_ratio = metrics.get("cash_flow", 0) / max(metrics.get("net_profit", 1), 1)
            if cash_ratio > 0.8:
                advantages.append("现金流状况良好")
            else:
                disadvantages.append("现金流质量需关注")

            suggestions = [
                "建议持续加大研发投入以保持技术竞争力",
                "优化研发项目组合，聚焦高转化率项目",
                "建立研发效率跟踪机制，定期评估投入产出",
                "关注现金流管理，确保研发投入可持续",
            ]

            return BenchmarkAnalysis(
                radar_data=radar_data,
                advantages=advantages if advantages else ["各项指标表现平稳"],
                disadvantages=disadvantages if disadvantages else ["无明显劣势"],
                suggestions=suggestions
            )
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

QUERY_TYPE_PATTERNS = {
    "investment": ["投资", "值得投资", "投资价值", "投资建议", "投资亮点", "风险因素", "是否值得", "股票", "买入", "持有"],
    "operation": ["运营策略", "调整建议", "如何改进", "优化建议", "发展建议", "经营策略", "业务调整", "转型"],
    "risk": ["风险", "预警", "债务危机", "财务风险", "经营风险", "资金风险", "流动性", "违约", "亏损"],
    "financial_data": ["营收", "收入", "净利润", "利润", "研发费用", "资产", "负债", "现金流", "ROE", "利润率", "财务指标"],
    "industry_comparison": ["对比", "排名", "哪家", "最好", "最差", "高低", "比较", "优于", "劣于", "差异"],
    "trend": ["趋势", "预测", "未来", "增长", "下滑", "下降", "展望", "预期", "发展空间"],
    "comprehensive": []
}


def classify_query(query: str) -> tuple[str, List[str]]:
    """分类问题类型"""
    query_lower = query.lower()
    
    for qtype, keywords in QUERY_TYPE_PATTERNS.items():
        if qtype == "comprehensive":
            continue
        for keyword in keywords:
            if keyword in query:
                return qtype, keywords
    
    return "comprehensive", []


def get_prompt_for_type(query_type: str, context_text: str, query: str, companies: List[Dict]) -> str:
    """根据问题类型生成专用prompt"""
    company_list = ", ".join([c.get("name", "未知") for c in companies[:10]])
    
    prompts = {
        "investment": f"""基于以下财务年报数据，请对相关企业进行投资价值分析。

上下文信息：
{context_text}

涉及企业：{company_list}

用户问题：{query}

请按以下JSON格式返回分析结果：
{{
    "summary": "总体投资价值概述（1-2句话）",
    "highlights": ["投资亮点1", "投资亮点2", "投资亮点3"],
    "risks": ["风险因素1", "风险因素2", "风险因素3"],
    "recommendations": ["短期建议", "中期建议", "长期建议"],
    "key_metrics": {{"指标名": "数值", ...}}
}}

只返回JSON格式。""",

        "operation": f"""基于以下财务年报数据，请提供运营策略调整建议。

上下文信息：
{context_text}

涉及企业：{company_list}

用户问题：{query}

请按以下JSON格式返回策略建议：
{{
    "current_status": "当前经营状况概述",
    "strategy_adjustments": ["策略调整1", "策略调整2", "策略调整3", "策略调整4"],
    "rd_enhancement": ["研发强化措施1", "研发强化措施2"],
    "cost_optimization": ["成本优化措施1", "成本优化措施2"],
    "market_expansion": ["市场拓展措施1", "市场拓展措施2"],
    "risk_control": ["风险管控措施1", "风险管控措施2"]
}}

只返回JSON格式。""",

        "risk": f"""基于以下财务年报数据，请进行风险预警分析。

上下文信息：
{context_text}

涉及企业：{company_list}

用户问题：{query}

请按以下JSON格式返回风险分析：
{{
    "risk_level": "高/中/低",
    "risk_score": 0-100的数值,
    "identified_risks": [
        {{"type": "风险类型", "severity": "严重程度", "description": "风险描述", "suggestion": "应对建议"}}
    ],
    "early_warning_indicators": ["预警指标1", "预警指标2"],
    "risk_mitigation": ["风险缓释措施1", "风险缓释措施2"]
}}

只返回JSON格式。""",

        "financial_data": f"""基于以下财务年报数据，请提供详细的财务数据查询结果。

上下文信息：
{context_text}

涉及企业：{company_list}

用户问题：{query}

请按以下JSON格式返回财务数据：
{{
    "summary": "财务数据摘要",
    "data_table": [
        {{"company": "公司名", "metric": "指标名", "value": "数值", "unit": "单位", "change": "同比变化"}}
    ],
    "analysis": "数据分析说明",
    "calculation_details": {{"指标名": "计算过程"}}
}}

只返回JSON格式。""",

        "industry_comparison": f"""基于以下财务年报数据，请进行行业对比分析。

上下文信息：
{context_text}

涉及企业：{company_list}

用户问题：{query}

请按以下JSON格式返回对比分析：
{{
    "comparison_dimension": "对比维度",
    "ranking": [
        {{"rank": 1, "company": "公司名", "metric": "指标名", "value": "数值", "percentile": "百分位"}}
    ],
    "benchmark_data": {{"指标名": "行业均值"}},
    "insights": ["洞察1", "洞察2", "洞察3"]
}}

只返回JSON格式。""",

        "trend": f"""基于以下财务年报数据，请进行趋势分析和预测。

上下文信息：
{context_text}

涉及企业：{company_list}

用户问题：{query}

请按以下JSON格式返回趋势分析：
{{
    "current_trend": "当前趋势概述",
    "trend_indicators": [
        {{"indicator": "指标名", "trend": "上升/下降/平稳", "magnitude": "变化幅度", "confidence": "置信度"}}
    ],
    "future_prediction": "未来预测说明",
    "scenario_analysis": {{
        "optimistic": "乐观情景预测",
        "moderate": "中性情景预测",
        "pessimistic": "悲观情景预测"
    }},
    "driving_factors": ["驱动因素1", "驱动因素2"]
}}

只返回JSON格式。""",

        "comprehensive": f"""基于以下财务年报数据，请提供全面的综合财务分析报告。

上下文信息：
{context_text}

涉及企业：{company_list}

用户问题：{query}

请按以下JSON格式返回综合分析：
{{
    "executive_summary": "执行摘要（3-5句话概述核心发现）",
    "key_findings": ["关键发现1", "关键发现2", "关键发现3"],
    "detailed_analysis": {{
        "financial_health": "财务健康状况分析",
        "operational_efficiency": "运营效率分析",
        "growth_potential": "增长潜力分析",
        "risk_assessment": "风险评估分析"
    }},
    "conclusions": ["结论1", "结论2", "结论3"],
    "recommended_actions": ["建议行动1", "建议行动2"]
}}

只返回JSON格式。"""
    }
    
    return prompts.get(query_type, prompts["comprehensive"])


@app.post("/api/ask", response_model=RagQueryResponse)
async def ask_question(question: Dict[str, str]):
    try:
        query = question.get("question", "")
        if not query:
            raise HTTPException(status_code=400, detail="Question is required")

        query_type, matched_keywords = classify_query(query)
        
        rag = RAGEngine()
        retrieved = rag.retrieve(query, top_k=7)
        
        context_text = "\n\n".join([f"【来源】{c.get('content', '')[:600]}" for c in retrieved])
        
        companies = get_all_companies()
        
        from openai import OpenAI
        import os
        client = OpenAI(
            api_key=os.getenv("ZHIPU_API_KEY"),
            base_url="https://open.bigmodel.cn/api/paas/v4"
        )

        prompt = get_prompt_for_type(query_type, context_text, query, companies)

        response = client.chat.completions.create(
            model="glm-4-flash",
            messages=[
                {"role": "system", "content": "你是一个专业的财务分析助手，擅长从年报和数据中提取关键信息，并生成结构化的JSON分析报告。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
        )

        raw_answer = response.choices[0].message.content
        
        try:
            if raw_answer.startswith("```json"):
                raw_answer = raw_answer[7:]
            if raw_answer.startswith("```"):
                raw_answer = raw_answer[3:]
            if raw_answer.endswith("```"):
                raw_answer = raw_answer[:-3]
            
            import json
            structured_data = json.loads(raw_answer.strip())
            formatted_answer = json.dumps(structured_data, ensure_ascii=False, indent=2)
            metadata = {"structured": True, "query_type": query_type}
        except:
            formatted_answer = raw_answer
            metadata = {"structured": False, "query_type": query_type}

        sources = []
        for c in retrieved:
            sources.append({
                "source": c.get("metadata", {}).get("source", "Unknown"),
                "page": c.get("metadata", {}).get("page", "N/A"),
                "content": c.get("content", "")[:200]
            })

        return RagQueryResponse(
            answer=formatted_answer,
            answer_type=query_type,
            sources=sources,
            metadata=metadata
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/companies")
async def get_companies(sector: str = None):
    try:
        client = chromadb.PersistentClient(path=VECTOR_STORE_DIR)
        collection = client.get_or_create_collection(name="company_reports")
        
        all_data = collection.get()
        companies_set = set()
        sectors_map = {}
        
        for metadata in all_data.get("metadatas", []):
            if metadata:
                filename = metadata.get("filename", "")
                if filename:
                    companies_set.add(filename)
                    sector_name = metadata.get("sector", "其他")
                    if sector_name not in sectors_map:
                        sectors_map[sector_name] = set()
                    sectors_map[sector_name].add(filename)
        
        all_companies = sorted(list(companies_set))
        
        if sector and sector != "全部":
            if sector in sectors_map:
                filtered_companies = sorted(sectors_map[sector])
            else:
                filtered_companies = []
        else:
            filtered_companies = all_companies
        
        return {
            "companies": filtered_companies,
            "count": len(filtered_companies),
            "all_companies": all_companies,
            "sectors": list(sectors_map.keys()),
            "sectors_map": {k: sorted(v) for k, v in sectors_map.items()}
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/industry-average")
async def get_industry_avg():
    try:
        return get_industry_average()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/company/{company_name}")
async def get_company(company_name: str):
    try:
        metrics = get_company_metrics(company_name)
        if not metrics:
            raise HTTPException(status_code=404, detail="Company not found")
        return metrics
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/rag-query")
async def rag_query_endpoint(question: Dict[str, str]):
    """基于RAG的智能问答"""
    try:
        query = question.get("question", "")
        if not query:
            raise HTTPException(status_code=400, detail="问题不能为空")
        
        client = chromadb.PersistentClient(path=VECTOR_STORE_DIR)
        collection = client.get_or_create_collection(name="company_reports")
        
        emb = get_embedding(query)
        results = collection.query(query_embeddings=[emb], n_results=5)
        
        if not results['documents'] or not results['documents'][0]:
            return {"answer": "抱歉，未找到相关信息。", "sources": [], "question": query}
        
        # 2. 构建上下文
        context_parts = []
        sources = []
        for i, (doc, metadata) in enumerate(zip(results['documents'][0], results['metadatas'][0])):
            filename = metadata.get('filename', '未知')
            context_parts.append(f"【{filename}】\n{doc[:400]}")
            sources.append({
                "source": filename,
                "content": doc[:200] + "..." if len(doc) > 200 else doc
            })
        
        context = "\n\n".join(context_parts)
        
        # 3. 生成答案
        prompt = f"""你是一个专业的金融分析师，擅长分析上市公司年报和财务数据。

基于以下参考资料，请回答用户的问题。如果资料中没有相关信息，请基于已有信息进行分析。

【参考资料】
{context}

【用户问题】
{query}

请给出专业、详细、有依据的分析回答。回答要结构清晰，重点突出。"""
        
        try:
            answer = call_zhipu(
                prompt,
                system_prompt="你是一个专业的金融分析师。",
                temperature=0.3
            )
        except Exception as e:
            answer = f"生成答案时出错，请稍后重试。错误: {str(e)}"
        
        return {
            "answer": answer,
            "sources": sources,
            "question": query
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/parse-pdf")
async def parse_pdf_endpoint(file: UploadFile = File(...)):
    """用户上传PDF文件，解析并返回内容"""
    try:
        import tempfile
        import pypdf
        import chromadb
        
        os.makedirs("./uploads", exist_ok=True)
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
        
        try:
            reader = pypdf.PdfReader(tmp_path)
            text_parts = []
            
            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                if text:
                    text_parts.append(f"--- 第{i+1}页 ---\n{text}")
            
            full_text = "\n\n".join(text_parts)
            
            client = chromadb.PersistentClient(path="./vector_store")
            collection = client.get_or_create_collection(name="company_reports")
            
            chunks = []
            lines = full_text.split("\n")
            current_chunk = []
            current_len = 0
            chunk_size = 500
            
            for line in lines:
                current_chunk.append(line)
                current_len += len(line)
                if current_len >= chunk_size and current_chunk:
                    chunks.append(" ".join(current_chunk))
                    current_chunk = []
                    current_len = 0
            if current_chunk:
                chunks.append(" ".join(current_chunk))
            
            filename = file.filename or "uploaded_pdf"
            ids = [f"{filename}_{i}" for i in range(len(chunks))]
            metadatas = [{"filename": filename, "source": "uploaded"} for _ in chunks]
            embeddings = [get_embedding(chunk) for chunk in chunks]
            
            collection.add(
                ids=ids,
                documents=chunks,
                metadatas=metadatas,
                embeddings=embeddings
            )
            
            query_emb = get_embedding(f"基于{filename}的内容回答问题")
            results = collection.query(query_embeddings=[query_emb], n_results=3)
            
            context = "\n\n".join([f"【{results['metadatas'][0][j].get('filename')}】\n{results['documents'][0][j][:400]}" 
                                   for j in range(len(results['documents'][0]))])
            
            prompt = f"""基于以下PDF内容回答问题：

【PDF内容】
{context}

请简要总结这份PDF的核心内容，包括主要数据、结论和建议。

总结："""
            
            try:
                summary = call_zhipu(prompt, temperature=0.3)
            except Exception as e:
                summary = f"解析完成，请查看原文内容。生成摘要失败: {str(e)}"
            
            return {
                "success": True,
                "filename": filename,
                "pages": len(reader.pages),
                "text_length": len(full_text),
                "chunks_count": len(chunks),
                "text": full_text[:5000] + ("..." if len(full_text) > 5000 else ""),
                "summary": summary
            }
            
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
                
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/parse-pdf-query")
async def parse_pdf_query_endpoint(data: Dict[str, str]):
    """基于已上传的PDF内容回答问题"""
    try:
        query = data.get("question", "")
        if not query:
            raise HTTPException(status_code=400, detail="问题不能为空")
        
        client = chromadb.PersistentClient(path="./vector_store")
        collection = client.get_or_create_collection(name="company_reports")
        
        query_emb = get_embedding(query)
        results = collection.query(query_embeddings=[query_emb], n_results=5)
        
        if not results['documents'] or not results['documents'][0]:
            return {"answer": "未找到相关PDF内容，请先上传PDF文件。", "sources": []}
        
        context_parts = []
        sources = []
        for i, (doc, metadata) in enumerate(zip(results['documents'][0], results['metadatas'][0])):
            filename = metadata.get('filename', '未知')
            context_parts.append(f"【{filename}】\n{doc[:400]}")
            sources.append({"source": filename, "content": doc[:200] + "..."})
        
        context = "\n\n".join(context_parts)
        
        prompt = f"""基于以下PDF内容回答用户的问题：

【参考资料】
{context}

【用户问题】
{query}

请给出专业、详细的分析回答。"""
        
        try:
            answer = call_zhipu(
                prompt,
                system_prompt="你是一个专业的金融分析师。",
                temperature=0.3
            )
        except Exception as e:
            answer = f"生成答案时出错: {str(e)}"
        
        return {
            "answer": answer,
            "sources": sources,
            "question": query
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/agent-query")
async def agent_query_endpoint(data: Dict[str, Any]):
    """
    统一的多智能体辩论问答入口
    
    请求参数:
    - question: 用户问题
    - user_type: 用户类型 (investor/executive/regulator)
    - company: 选定的公司
    - uploaded_pdf: 上传的PDF文件名
    """
    try:
        question = data.get("question", "")
        user_type = data.get("user_type", "investor")
        company = data.get("company", "")
        uploaded_pdf = data.get("uploaded_pdf", "")
        
        if not question:
            raise HTTPException(status_code=400, detail="问题不能为空")
        
        full_question = question
        if company:
            full_question = f"关于{company}：{question}"
        if uploaded_pdf:
            full_question = f"基于上传的PDF{uploaded_pdf}：{question}"
        
        agent = get_debate_agent()
        result = agent.run(full_question, user_type)
        
        final_answer = f"""## 分析结论

{result.judge_verdict}

---

### 多头观点
{result.bull_analysis}

---

### 空头观点
{result.bear_analysis}

---

**置信度**: {result.confidence}%
**意图类型**: {result.intent_type}
**参考来源**: {', '.join(set(result.sources))}
"""
        
        return {
            "answer": final_answer,
            "sources": list(set(result.sources)),
            "confidence": result.confidence,
            "intent_type": result.intent_type,
            "bull_analysis": result.bull_analysis,
            "bear_analysis": result.bear_analysis,
            "judge_verdict": result.judge_verdict,
            "question": question
        }
        
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/agent-query-simple")
async def agent_query_simple_endpoint(data: Dict[str, Any]):
    """简化版问答（只返回最终答案）"""
    try:
        question = data.get("question", "")
        user_type = data.get("user_type", "investor")
        
        if not question:
            raise HTTPException(status_code=400, detail="问题不能为空")
        
        agent = get_debate_agent()
        answer = agent.run_simple(question, user_type)
        
        return {
            "answer": answer,
            "question": question
        }
        
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
