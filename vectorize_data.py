#!/usr/bin/env python3
"""
RAG向量化入库脚本
支持板块分类的数据加载、向量化、入库

使用Ollama API进行embedding
"""

import os
import sys
import glob
import json
import requests
from pathlib import Path
from typing import Dict, List, Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import chromadb
    from tqdm import tqdm
except ImportError as e:
    print(f"缺少依赖: {e}")
    print("\n请运行以下命令安装依赖:")
    print("pip install chromadb tqdm")
    sys.exit(1)

DATA_DIR = "./data"
VECTOR_STORE_DIR = "./vector_store"
COLLECTION_NAME = "company_reports"
OLLAMA_URL = "http://localhost:11434"
EMBEDDING_MODEL = "bge-m3"

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

# 公司行业映射
COMPANY_SECTORS = {
    # 信息技术（20家）
    "世纪鼎利": {"板块": "信息技术", "子板块": "软件服务"},
    "中新赛克": {"板块": "信息技术", "子板块": "软件服务"},
    "亚联发展": {"板块": "信息技术", "子板块": "软件服务"},
    "南网数字": {"板块": "信息技术", "子板块": "软件服务"},
    "吴通控股": {"板块": "信息技术", "子板块": "软件服务"},
    "四方精创": {"板块": "信息技术", "子板块": "软件服务"},
    "壹网壹创": {"板块": "信息技术", "子板块": "软件服务"},
    "天源迪科": {"板块": "信息技术", "子板块": "软件服务"},
    "工大科雅": {"板块": "信息技术", "子板块": "软件服务"},
    "广立微": {"板块": "信息技术", "子板块": "软件服务"},
    "广联达": {"板块": "信息技术", "子板块": "软件服务"},
    "昆仑万维": {"板块": "信息技术", "子板块": "软件服务"},
    "普联软件": {"板块": "信息技术", "子板块": "软件服务"},
    "润泽科技": {"板块": "信息技术", "子板块": "软件服务"},
    "理工能科": {"板块": "信息技术", "子板块": "软件服务"},
    "科蓝软件": {"板块": "信息技术", "子板块": "软件服务"},
    "若羽臣": {"板块": "信息技术", "子板块": "软件服务"},
    "荣联科技": {"板块": "信息技术", "子板块": "软件服务"},
    "锐明技术": {"板块": "信息技术", "子板块": "软件服务"},
    "高伟达软件股份有限公司": {"板块": "信息技术", "子板块": "软件服务"},
    
    # 水电煤气（9家）
    "中原环保": {"板块": "水电煤气", "子板块": "环保"},
    "中山公用": {"板块": "水电煤气", "子板块": "公用事业"},
    "中电环保": {"板块": "水电煤气", "子板块": "环保"},
    "湖南发展": {"板块": "水电煤气", "子板块": "电力"},
    "甘肃能源": {"板块": "水电煤气", "子板块": "电力"},
    "穗恒运Ａ": {"板块": "水电煤气", "子板块": "电力"},
    "银星能源": {"板块": "水电煤气", "子板块": "电力"},
    "闽东电力": {"板块": "水电煤气", "子板块": "电力"},
    "黔源电力": {"板块": "水电煤气", "子板块": "电力"},
    
    # 农林牧渔（7家）
    "众兴菌业": {"板块": "农林牧渔", "子板块": "种植"},
    "华英农业": {"板块": "农林牧渔", "子板块": "养殖"},
    "天邦食品": {"板块": "农林牧渔", "子板块": "养殖"},
    "正邦科技": {"板块": "农林牧渔", "子板块": "养殖"},
    "牧原股份": {"板块": "农林牧渔", "子板块": "养殖"},
    "登海种业": {"板块": "农林牧渔", "子板块": "种植"},
    "雪榕生物": {"板块": "农林牧渔", "子板块": "种植"},
    
    # 金融业（7家）
    "中粮资本": {"板块": "金融业", "子板块": "多元金融"},
    "华林证券": {"板块": "金融业", "子板块": "证券"},
    "国海证券": {"板块": "金融业", "子板块": "证券"},
    "山西证券": {"板块": "金融业", "子板块": "证券"},
    "瑞达期货": {"板块": "金融业", "子板块": "期货"},
    "越秀资本": {"板块": "金融业", "子板块": "多元金融"},
    "长江证券": {"板块": "金融业", "子板块": "证券"},
}


def get_embedding(text: str, model: str = EMBEDDING_MODEL) -> list:
    """使用Ollama API获取文本embedding"""
    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": model, "prompt": text},
        timeout=60
    )
    if response.status_code == 200:
        return response.json()["embedding"]
    else:
        raise Exception(f"Embedding API错误: {response.status_code}")


def get_embeddings_batch(texts: list, model: str = EMBEDDING_MODEL, batch_size: int = 10):
    """批量获取embedding"""
    embeddings = []
    for i in tqdm(range(0, len(texts), batch_size), desc="生成向量"):
        batch = texts[i:i+batch_size]
        for text in batch:
            emb = get_embedding(text, model)
            embeddings.append(emb)
    return embeddings


def load_markdown_files() -> List[Dict[str, Any]]:
    """加载所有markdown文件"""
    documents = []
    
    for sector_dir in os.listdir(DATA_DIR):
        sector_path = os.path.join(DATA_DIR, sector_dir)
        if not os.path.isdir(sector_path):
            continue
        
        md_files = glob.glob(os.path.join(sector_path, "*.md"))
        for filepath in md_files:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            filename = os.path.basename(filepath).replace('.md', '')
            sector_info = COMPANY_SECTORS.get(filename, {"板块": sector_dir, "子板块": "其他"})
            
            documents.append({
                "content": content,
                "filename": filename,
                "source": filepath,
                "sector": sector_info.get("板块", sector_dir),
                "subsector": sector_info.get("子板块", "其他")
            })
            print(f"  ✓ 加载: {filename} ({sector_info.get('板块', sector_dir)}/{sector_info.get('子板块', '其他')})")
    
    print(f"找到 {len(documents)} 个Markdown文件")
    return documents


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
    """将文本分块"""
    chunks = []
    lines = text.split('\n')
    current_chunk = []
    current_len = 0
    
    for line in lines:
        line_len = len(line)
        if current_len + line_len > chunk_size and current_chunk:
            chunks.append('\n'.join(current_chunk))
            current_chunk = current_chunk[-3:] if len(current_chunk) > 3 else current_chunk
            current_len = sum(len(l) for l in current_chunk)
        
        current_chunk.append(line)
        current_len += line_len
    
    if current_chunk:
        chunks.append('\n'.join(current_chunk))
    
    return chunks


def vectorize_and_store(documents: List[Dict[str, Any]], clear_existing: bool = True):
    """向量化并存储"""
    print(f"\n开始向量化入库...")
    
    os.makedirs(VECTOR_STORE_DIR, exist_ok=True)
    
    client = chromadb.PersistentClient(path=VECTOR_STORE_DIR)
    
    if clear_existing:
        try:
            client.delete_collection(name=COLLECTION_NAME)
            print(f"已删除旧Collection: {COLLECTION_NAME}")
        except:
            pass
    
    collection = client.get_or_create_collection(name=COLLECTION_NAME)
    
    all_chunks = []
    
    print("分块处理...")
    for doc in tqdm(documents, desc="处理文档"):
        chunks = chunk_text(doc["content"])
        for i, chunk in enumerate(chunks):
            if len(chunk.strip()) < 50:
                continue
            
            chunk_id = f"{doc['filename']}_{i}"
            all_chunks.append({
                "id": chunk_id,
                "content": chunk,
                "filename": doc["filename"],
                "source": doc["source"],
                "sector": doc.get("sector", "其他"),
                "subsector": doc.get("subsector", "其他")
            })
    
    print(f"生成了 {len(all_chunks)} 个文本块")
    
    print("\n开始生成向量...")
    texts = [c["content"] for c in all_chunks]
    
    try:
        embeddings = get_embeddings_batch(texts, batch_size=5)
    except Exception as e:
        print(f"批量embedding失败: {e}")
        print("尝试逐个生成...")
        embeddings = []
        for text in tqdm(texts, desc="生成向量"):
            emb = get_embedding(text)
            embeddings.append(emb)
    
    print("\n存储到向量数据库...")
    ids = [c["id"] for c in all_chunks]
    documents_list = [c["content"] for c in all_chunks]
    metadatas = [{
        "filename": c["filename"],
        "sector": c.get("sector", "其他"),
        "subsector": c.get("subsector", "其他")
    } for c in all_chunks]
    
    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=documents_list,
        metadatas=metadatas
    )
    
    print(f"✓ 向量入库完成，共 {collection.count()} 条记录")
    
    return collection


def get_companies_by_sector(sector: str = None) -> Dict[str, List[str]]:
    """获取公司列表（可选按板块筛选）"""
    companies = {"信息技术": [], "水电煤气": [], "农林牧渔": [], "金融业": []}
    
    for filename, info in COMPANY_SECTORS.items():
        sector_name = info.get("板块", "其他")
        if sector_name in companies:
            companies[sector_name].append(filename)
    
    if sector:
        return companies.get(sector, [])
    
    return companies


def main():
    print("="*60)
    print("RAG向量化入库脚本（支持板块分类）")
    print("="*60)
    
    print(f"\n使用Embedding模型: {EMBEDDING_MODEL}")
    
    if not os.path.exists(DATA_DIR):
        print(f"错误: 数据目录不存在: {DATA_DIR}")
        return
    
    print("\n步骤1: 加载Markdown文件")
    documents = load_markdown_files()
    
    print("\n步骤2: 向量化 + 入库")
    collection = vectorize_and_store(documents, clear_existing=True)
    
    print("\n步骤3: 保存配置和板块信息")
    config = {
        "vector_store_dir": VECTOR_STORE_DIR,
        "collection_name": COLLECTION_NAME,
        "embedding_model": EMBEDDING_MODEL,
        "llm_model": "智谱glm-4-flash",
        "ollama_url": OLLAMA_URL,
        "chunk_size": CHUNK_SIZE,
        "documents_count": len(documents),
        "chunks_count": collection.count()
    }
    with open(os.path.join(VECTOR_STORE_DIR, "config.json"), 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    # 保存板块公司映射
    sector_companies = get_companies_by_sector()
    with open(os.path.join(VECTOR_STORE_DIR, "sectors.json"), 'w', encoding='utf-8') as f:
        json.dump(sector_companies, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*60)
    print("✓ 向量化入库完成!")
    print("="*60)
    print(f"向量数据库: {VECTOR_STORE_DIR}")
    print(f"文档数量: {len(documents)}")
    print(f"向量数量: {collection.count()}")
    print(f"\n板块分布:")
    for sector, companies in sector_companies.items():
        print(f"  - {sector}: {len(companies)}家公司")


if __name__ == "__main__":
    main()
