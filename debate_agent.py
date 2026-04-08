"""
多智能体辩论系统
Multi-Agent Debate System

核心架构:
- Router Agent: 意图识别，决定调用哪些工具
- Bull Agent: 多头分析，寻找支持证据
- Bear Agent: 空头分析，寻找反对证据
- Judge Agent: 综合裁判，得出最终结论

LLM: 智谱 glm-4-flash
Embedding: 本地 Ollama bge-m3
"""

import requests
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum
from tools.zhipu_client import call_zhipu, call_zhipu_messages

OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "bge-m3"


class IntentType(Enum):
    RISK_ANALYSIS = "risk_analysis"           # 风险分析
    COMPETITOR_COMPARISON = "comparison"       # 竞品对比
    SECTOR_RANKING = "ranking"               # 板块排名
    CAUSAL_ANALYSIS = "causal"               # 归因分析
    INQUIRY_LETTER = "inquiry_letter"        # 问询函生成
    RD_DIAGNOSIS = "rd_diagnosis"           # 研发诊断
    VALUATION = "valuation"                   # 估值分析
    GENERAL = "general"                      # 通用问答


@dataclass
class DebateResult:
    """辩论结果"""
    bull_analysis: str       # 多头分析
    bear_analysis: str       # 空头分析
    judge_verdict: str       # 裁判结论
    confidence: float        # 置信度
    sources: List[str]       # 参考来源
    intent_type: str         # 意图类型


def get_embedding(text: str) -> list:
    """获取文本embedding"""
    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": EMBEDDING_MODEL, "prompt": text},
        timeout=60
    )
    return response.json()["embedding"]


def chat_with_llm(messages: List[Dict], temperature: float = 0.3) -> str:
    """调用智谱 LLM 生成回答"""
    return call_zhipu_messages(messages, temperature=temperature)


class RouterAgent:
    """路由智能体 - 意图识别"""
    
    SYSTEM_PROMPT = """你是一个专业的金融分析助手。你的任务是识别用户问题的意图类型。

可选的意图类型：
1. risk_analysis - 风险分析（如：分析某公司的风险、哪些公司有风险）
2. comparison - 竞品对比（如：和XX比怎么样、哪家更好）
3. ranking - 板块排名（如：哪个最好、排名、排行榜）
4. causal - 归因分析（如：为什么XX、原因是什么）
5. inquiry_letter - 问询函生成（如：生成问询函、需要发问询函吗）
6. rd_diagnosis - 研发诊断（如：研发效率怎么样、研发投入分析）
7. valuation - 估值分析（如：估值合理吗、PE、PS）
8. general - 通用问答（其他问题）

请只返回一个意图类型名称，如：risk_analysis"""

    def __init__(self):
        pass
    
    def identify_intent(self, question: str) -> IntentType:
        """识别用户意图"""
        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {"role": "user", "content": f"用户问题：{question}"}
        ]
        
        try:
            result = chat_with_llm(messages, temperature=0.1)
            result = result.strip().lower()
            
            for intent in IntentType:
                if intent.value in result:
                    return intent
            
            return IntentType.GENERAL
        except Exception as e:
            print(f"意图识别错误: {e}")
            return IntentType.GENERAL
    
    def get_prompt_suffix(self, intent: IntentType) -> str:
        """获取针对特定意图的提示后缀"""
        suffixes = {
            IntentType.RISK_ANALYSIS: "请重点分析风险因素，包括财务风险、经营风险、行业风险。",
            IntentType.COMPETITOR_COMPARISON: "请从多个维度对比两家公司的优劣。",
            IntentType.SECTOR_RANKING: "请给出排名和评分依据。",
            IntentType.CAUSAL_ANALYSIS: "请分析原因并给出数据支撑。",
            IntentType.INQUIRY_LETTER: "请生成一份专业的问询函草稿。",
            IntentType.RD_DIAGNOSIS: "请重点分析研发投入产出效率。",
            IntentType.VALUATION: "请分析当前估值是否合理。",
            IntentType.GENERAL: "请给出全面、客观的分析。"
        }
        return suffixes.get(intent, suffixes[IntentType.GENERAL])


class DataAgent:
    """数据智能体 - 检索相关数据"""
    
    def __init__(self, vector_store_path: str = "./vector_store"):
        self.vector_store_path = vector_store_path
        import chromadb
        from chromadb.utils import embedding_functions
        self.ollama_ef = embedding_functions.OllamaEmbeddingFunction(
            model_name="bge-m3",
            url=f"{OLLAMA_URL}/api/embeddings"
        )
    
    def retrieve(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """检索相关文档"""
        import chromadb
        client = chromadb.PersistentClient(path=self.vector_store_path)
        collection = client.get_or_create_collection(name="company_reports")
        
        emb = get_embedding(query)
        results = collection.query(query_embeddings=[emb], n_results=top_k)
        
        if not results['documents'] or not results['documents'][0]:
            return {"documents": [], "sources": []}
        
        docs = []
        sources = []
        for i, (doc, metadata) in enumerate(zip(results['documents'][0], results['metadatas'][0])):
            docs.append(doc)
            sources.append(metadata.get('filename', '未知来源'))
        
        return {
            "documents": docs,
            "sources": list(set(sources))
        }
    
    def get_context(self, query: str) -> str:
        """获取检索到的上下文"""
        result = self.retrieve(query)
        if not result['documents']:
            return "未找到相关数据。"
        
        context_parts = []
        for i, doc in enumerate(result['documents'][:3]):
            context_parts.append(f"[参考资料{i+1}]\n{doc[:500]}")
        
        return "\n\n".join(context_parts)


class BullAgent:
    """多头智能体 - 寻找支持证据"""
    
    SYSTEM_PROMPT = """你是一个专业的财务分析师，负责提出【看多】观点。

## 你的任务
分析公司数据，找出支持该公司具有投资价值或运营良好的证据。

## 输出要求（必须严格遵守）
只输出以下格式，不要输出任何其他内容：

多头观点：
1. [观点1，引用具体数据]
2. [观点2，引用具体数据]
3. [观点3，引用具体数据]

## 注意事项
- 每个观点必须引用具体数据（营收、利润、毛利率等）
- 不要输出空头观点
- 如果没有足够证据，输出：暂无充分的多头证据"""

    def __init__(self, data_agent: DataAgent):
        self.data_agent = data_agent
    
    def analyze(self, question: str, user_type: str = "investor") -> str:
        """执行多头分析"""
        context = self.data_agent.get_context(question)
        
        role_context = {
            "investor": "从投资者角度分析，找出投资亮点",
            "executive": "从企业高管角度分析，找出经营优势",
            "regulator": "从监管角度分析，关注合规亮点"
        }.get(user_type, "")
        
        prompt = f"""{role_context}

用户问题：{question}

相关资料：
{context}

请严格按照要求格式输出多头观点。"""
        
        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]
        
        result = chat_with_llm(messages, temperature=0.3)
        if not result or len(result.strip()) < 10:
            return "暂无充分的多头证据"
        return result.strip()


class BearAgent:
    """空头智能体 - 寻找反对证据"""
    
    SYSTEM_PROMPT = """你是一个专业的风险分析师，负责提出【看空】观点。

## 你的任务
分析公司数据，找出该公司存在的风险或问题。

## 输出要求（必须严格遵守）
只输出以下格式，不要输出任何其他内容：

空头观点：
1. [风险点1，引用具体数据]
2. [风险点2，引用具体数据]
3. [风险点3，引用具体数据]

## 注意事项
- 每个风险点必须引用具体数据
- 不要输出多头观点
- 如果没有足够证据，输出：暂无充分的空头证据"""

    def __init__(self, data_agent: DataAgent):
        self.data_agent = data_agent
    
    def analyze(self, question: str, user_type: str = "investor") -> str:
        """执行空头分析"""
        context = self.data_agent.get_context(question)
        
        role_context = {
            "investor": "从投资者角度分析，找出风险因素",
            "executive": "从企业高管角度分析，找出经营问题",
            "regulator": "从监管角度分析，找出合规风险"
        }.get(user_type, "")
        
        prompt = f"""{role_context}

用户问题：{question}

相关资料：
{context}

请严格按照要求格式输出空头观点。"""
        
        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]
        
        result = chat_with_llm(messages, temperature=0.3)
        if not result or len(result.strip()) < 10:
            return "暂无充分的空头证据"
        return result.strip()


class JudgeAgent:
    """裁判智能体 - 综合评判"""
    
    SYSTEM_PROMPT = """你是一个裁判，负责综合多头和空头的观点，给出最终结论。

## 输出要求（必须严格遵守）
输出以下 JSON 格式，不要输出任何其他内容：

{
  "conclusion": "一句话总结（20字以内）",
  "confidence": 70,
  "suggestion": "建议内容（具体可操作）"
}

## 注意事项
- confidence 范围 0-100
- 如果多头更强，confidence > 50；如果空头更强，confidence < 50
- suggestion 要具体可操作"""

    def __init__(self):
        pass
    
    def judge(self, question: str, bull_analysis: str, bear_analysis: str, 
               user_type: str = "investor") -> Dict[str, Any]:
        """执行裁判判决"""
        role_context = {
            "investor": "作为投资者，请给出投资建议",
            "executive": "作为企业管理者，请给出改进建议",
            "regulator": "作为监管机构，请评估合规风险"
        }.get(user_type, "")
        
        prompt = f"""{role_context}

用户问题：{question}

=== 多头观点 ===
{bull_analysis}

=== 空头观点 ===
{bear_analysis}

请作为裁判，严格按照JSON格式输出结论。"""
        
        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]
        
        try:
            response = chat_with_llm(messages, temperature=0.2)
            response = response.strip()
            
            import re
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
                conclusion = str(data.get("conclusion", "综合分析完成"))
                confidence = data.get("confidence", 50)
                suggestion = str(data.get("suggestion", "建议结合更多数据决策"))
                return {
                    "verdict": f"{conclusion}\n\n建议：{suggestion}",
                    "confidence": confidence,
                    "suggestion": suggestion
                }
        except Exception as e:
            print(f"裁判解析错误: {e}")
        
        return {
            "verdict": f"综合多空分析：{bull_analysis[:80]}... 与 {bear_analysis[:80]}...，建议结合更多数据决策。",
            "confidence": 50,
            "suggestion": "建议结合更多数据做出决策"
        }


class DebateAgent:
    """辩论智能体 - 整合多智能体"""
    
    def __init__(self):
        self.data_agent = DataAgent()
        self.bull_agent = BullAgent(self.data_agent)
        self.bear_agent = BearAgent(self.data_agent)
        self.judge_agent = JudgeAgent()
        self.router = RouterAgent()
    
    def run(self, question: str, user_type: str = "investor") -> DebateResult:
        """
        三智能体辩论流程：
        1. Data Agent 检索相关资料
        2. Bull Agent 分析多头观点
        3. Bear Agent 分析空头观点
        4. Judge Agent 综合裁判
        """
        print(f"[Data Agent] 检索相关资料...")
        context = self.data_agent.get_context(question)
        sources = self.data_agent.retrieve(question)['sources']
        
        if "问询函" in question or "问询" in question:
            return self._generate_inquiry_letter(question, context, sources, user_type)
        
        print(f"[Bull Agent] 分析多头观点...")
        try:
            bull_analysis = self.bull_agent.analyze(question, user_type)
        except Exception as e:
            print(f"多头分析错误: {e}")
            bull_analysis = "暂无充分的多头证据"
        
        print(f"[Bear Agent] 分析空头观点...")
        try:
            bear_analysis = self.bear_agent.analyze(question, user_type)
        except Exception as e:
            print(f"空头分析错误: {e}")
            bear_analysis = "暂无充分的空头证据"
        
        print(f"[Judge Agent] 综合裁判...")
        try:
            judge_result = self.judge_agent.judge(question, bull_analysis, bear_analysis, user_type)
            verdict = judge_result["verdict"]
            confidence = judge_result["confidence"]
        except Exception as e:
            print(f"裁判判决错误: {e}")
            verdict = f"综合分析完成，建议结合更多数据决策。"
            confidence = 50
        
        intent_type = self._detect_intent(question)
        
        return DebateResult(
            bull_analysis=bull_analysis,
            bear_analysis=bear_analysis,
            judge_verdict=verdict,
            confidence=confidence,
            sources=sources,
            intent_type=intent_type
        )
    
    def _generate_inquiry_letter(self, question: str, context: str, sources: list, user_type: str) -> DebateResult:
        """生成问询函"""
        print(f"[辩论Agent] 生成问询函...")
        
        # 从上下文中提取公司名
        company = "相关企业"
        for src in sources:
            if src and src != "未知来源":
                company = src.replace(".md", "").strip()
                break
        
        inquiry_json_schema = '{"bull_view": "问询函标题和基本信息", "bear_view": "问询的具体问题（列出3-5个问题，每个问题要具体、可核查）", "judge_conclusion": "回复要求和截止日期等结尾内容", "confidence": 90}'

        prompt = f"""你是一个金融监管专家，请根据以下财务数据，生成一份专业的监管问询函。

相关数据：
{context}

公司名称：{company}

请按以下JSON格式返回问询函内容：
{inquiry_json_schema}

问询函必须包含：
1. 公司全称
2. 3-5个具体、可量化的问题
3. 要求回复的截止日期（设为收函后15个工作日）
4. 落款（深圳证券交易所/中国证券监督管理委员会）"""
        
        try:
            response = call_zhipu(prompt, system_prompt="你是一个专业的金融监管AI，必须输出有效的JSON格式。", temperature=0.2)
            
            import json
            import re
            
            clean_response = response.strip()
            if '```json' in clean_response:
                clean_response = clean_response.split('```json')[1].split('```')[0]
            elif '```' in clean_response:
                clean_response = clean_response.split('```')[1].split('```')[0]
            
            json_match = re.search(r'\{[\s\S]*\}', clean_response)
            if json_match:
                clean_response = json_match.group()
            
            data = json.loads(clean_response)
            bull_analysis_raw = data.get("bull_view", "")
            bear_analysis_raw = data.get("bear_view", "")
            verdict = data.get("judge_conclusion", "")
            confidence = data.get("confidence", 90)
            
            if isinstance(bull_analysis_raw, (dict, list)):
                bull_analysis = json.dumps(bull_analysis_raw, ensure_ascii=False)
            else:
                bull_analysis = str(bull_analysis_raw) if bull_analysis_raw else f"关于{company}的监管问询函"
            
            if isinstance(bear_analysis_raw, (dict, list)):
                bear_analysis = json.dumps(bear_analysis_raw, ensure_ascii=False)
            else:
                bear_analysis = str(bear_analysis_raw) if bear_analysis_raw else "请说明相关问题"
            
            if isinstance(verdict, (dict, list)):
                verdict = json.dumps(verdict, ensure_ascii=False)
            else:
                verdict = str(verdict) if verdict else f"请{company}于收到本函后15个工作日内书面回复。"
            
        except Exception as e:
            print(f"生成问询函错误: {e}")
            bull_analysis = f"关于{company}的监管问询函"
            bear_analysis = "1. 请说明公司当前经营状况\n2. 请解释主要财务指标变化原因\n3. 请阐述未来发展战略"
            verdict = f"请{company}于收到本函后15个工作日内书面回复。\n\n深圳证券交易所\n{__import__('datetime').date.today().strftime('%Y年%m月%d日')}"
            confidence = 85
        
        return DebateResult(
            bull_analysis=bull_analysis,
            bear_analysis=bear_analysis,
            judge_verdict=verdict,
            confidence=confidence,
            sources=sources,
            intent_type="inquiry_letter"
        )
    
    def _detect_intent(self, question: str) -> str:
        """检测问题意图"""
        if "风险" in question or "预警" in question:
            return "risk_analysis"
        elif "对比" in question or "比较" in question or "哪个好" in question:
            return "comparison"
        elif "排名" in question or "第几" in question:
            return "ranking"
        elif "研发" in question or "效率" in question:
            return "rd_diagnosis"
        elif "估值" in question or "PE" in question or "价值" in question:
            return "valuation"
        elif "问询" in question:
            return "inquiry_letter"
        return "general"
    
    def run_simple(self, question: str, user_type: str = "investor") -> str:
        """简化版本 - 直接返回最终答案"""
        result = self.run(question, user_type)
        
        return f"""## 分析结论

{result.judge_verdict}

---

### 多头观点
{result.bull_analysis}

---

### 空头观点
{result.bear_analysis}

---

**置信度**: {result.confidence}%
**参考来源**: {', '.join(result.sources) if result.sources else '无'}
"""


def test_debate():
    """测试辩论系统"""
    print("=" * 60)
    print("多智能体辩论系统测试")
    print("=" * 60)
    
    debate = DebateAgent()
    
    test_questions = [
        "分析高伟达软件的投资价值",
        "高伟达和科蓝软件对比，哪个更好？",
        "哪些公司存在财务风险？"
    ]
    
    for q in test_questions:
        print(f"\n问题: {q}")
        print("-" * 40)
        result = debate.run(q)
        print(f"\n置信度: {result.confidence}%")
        print(f"意图类型: {result.intent_type}")
        print(f"\n最终结论:\n{result.judge_verdict[:500]}...")
        print("=" * 60)


if __name__ == "__main__":
    test_debate()
