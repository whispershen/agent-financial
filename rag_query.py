#!/usr/bin/env python3
"""
RAG问答脚本
用户问题 → 检索向量库 → 融合上下文 → LLM生成答案
"""

import os
import sys
import json
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import chromadb
except ImportError:
    print("请安装chromadb: pip install chromadb")
    sys.exit(1)

VECTOR_STORE_DIR = "./vector_store"
OLLAMA_URL = "http://localhost:11434"
LLM_MODEL = "qwen2.5:7b"
EMBEDDING_MODEL = "bge-m3"
TOP_K = 5


def load_vector_store():
    """加载向量数据库"""
    client = chromadb.PersistentClient(path=VECTOR_STORE_DIR)
    collection = client.get_or_create_collection(name="company_reports")
    return collection


def get_embedding(text: str, model: str = EMBEDDING_MODEL) -> list:
    """获取文本embedding"""
    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": model, "prompt": text},
        timeout=60
    )
    if response.status_code == 200:
        return response.json()["embedding"]
    else:
        raise Exception(f"Embedding API错误: {response.status_code}")


def retrieve(query: str, collection, top_k: int = TOP_K):
    """检索相关文档"""
    query_embedding = get_embedding(query)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )
    return results


def build_context(results: dict) -> str:
    """构建上下文"""
    if not results['documents']:
        return "未找到相关信息。"
    
    context_parts = []
    for i, (doc, metadata, distance) in enumerate(zip(
        results['documents'][0],
        results['metadatas'][0],
        results['distances'][0]
    )):
        filename = metadata.get('filename', '未知来源')
        context_parts.append(f"【来源{i+1}: {filename}】\n{doc}\n")
    
    return "\n".join(context_parts)


def generate_answer(question: str, context: str, model: str = LLM_MODEL) -> str:
    """调用LLM生成答案"""
    prompt = f"""你是一个专业的金融分析师，擅长分析上市公司年报和财务数据。

基于以下参考资料，请回答用户的问题。如果资料中没有相关信息，请基于已有信息进行分析。

【参考资料】
{context}

【用户问题】
{question}

请给出专业、详细、有依据的分析回答。回答要结构清晰，重点突出。"""

    response = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": "你是一个专业的金融分析师。"},
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "options": {
                "temperature": 0.3,
                "top_p": 0.9
            }
        },
        timeout=300
    )
    
    if response.status_code == 200:
        return response.json()["message"]["content"]
    else:
        raise Exception(f"LLM API错误: {response.status_code}")


def rag_query(question: str, top_k: int = TOP_K):
    """RAG问答主流程"""
    print(f"\n问题: {question}")
    print("-" * 50)
    
    # 1. 检索
    print("步骤1: 检索相关文档...")
    collection = load_vector_store()
    results = retrieve(question, collection, top_k)
    
    # 2. 构建上下文
    print("步骤2: 构建上下文...")
    context = build_context(results)
    print(f"检索到 {len(results['documents'][0]) if results['documents'] else 0} 条相关内容")
    
    # 3. 生成答案
    print("步骤3: 生成答案...")
    answer = generate_answer(question, context)
    
    # 4. 返回结果
    sources = []
    if results['documents']:
        for doc, metadata in zip(results['documents'][0], results['metadatas'][0]):
            sources.append({
                "source": metadata.get('filename', '未知'),
                "content": doc[:200] + "..." if len(doc) > 200 else doc
            })
    
    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "context": context
    }


def interactive_mode():
    """交互模式"""
    print("=" * 60)
    print("RAG智能问答系统")
    print("=" * 60)
    print("输入问题后按回车查询，输入 'quit' 退出")
    print()
    
    collection = load_vector_store()
    
    while True:
        try:
            question = input("\n您的问题: ").strip()
            if question.lower() in ['quit', 'exit', 'q']:
                print("再见!")
                break
            if not question:
                continue
            
            result = rag_query(question)
            print("\n" + "=" * 60)
            print("答案:")
            print("=" * 60)
            print(result["answer"])
            
            print("\n" + "-" * 40)
            print("参考来源:")
            for i, src in enumerate(result["sources"], 1):
                print(f"  {i}. {src['source']}")
            
        except KeyboardInterrupt:
            print("\n\n再见!")
            break
        except Exception as e:
            print(f"错误: {e}")


def test_queries():
    """测试查询"""
    test_questions = [
        "高伟达的投资价值如何？",
        "工大科雅的研发投入情况？",
        "哪家公司的盈利能力最强？",
        "软件行业整体表现如何？",
        "哪些公司存在财务风险？"
    ]
    
    print("=" * 60)
    print("自动测试查询")
    print("=" * 60)
    
    for question in test_questions:
        result = rag_query(question)
        print("\n" + "=" * 60)
        print(f"问题: {question}")
        print("=" * 60)
        print(f"答案:\n{result['answer']}")
        print("\n参考来源:")
        for i, src in enumerate(result["sources"], 1):
            print(f"  {i}. {src['source']}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--test":
            test_queries()
        else:
            result = rag_query(sys.argv[1])
            print(result["answer"])
    else:
        interactive_mode()
