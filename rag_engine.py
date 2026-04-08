import pypdf
import chromadb
from chromadb.config import Settings
import os
from typing import List, Dict, Any
import json
from dotenv import load_dotenv

load_dotenv()


class RAGEngine:
    def __init__(self, persist_dir: str = "./vector_store"):
        self.persist_dir = persist_dir
        self.embeddings = []
        from chromadb.utils import embedding_functions
        self.ollama_ef = embedding_functions.OllamaEmbeddingFunction(
            model_name="bge-m3",
            url="http://localhost:11434/api/embeddings"
        )
        self._init_chroma()

    def _init_chroma(self):
        self.chroma_client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection = self.chroma_client.get_or_create_collection(
            name="company_reports", 
            metadata={"company": "string"}
        )

    def extract_text_from_pdf(self, pdf_path: str) -> List[Dict[str, Any]]:
        chunks = []
        reader = pypdf.PdfReader(pdf_path)
        
        for page_num, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                lines = text.split("\n")
                current_chunk = []
                current_len = 0
                chunk_size = 500

                for line in lines:
                    current_chunk.append(line)
                    current_len += len(line)
                    if current_len >= chunk_size:
                        chunk_text = " ".join(current_chunk)
                        chunks.append(
                            {
                                "text": chunk_text,
                                "page": page_num + 1,
                                "source": os.path.basename(pdf_path),
                            }
                        )
                        current_chunk = []
                        current_len = 0

                if current_chunk:
                    chunk_text = " ".join(current_chunk)
                    chunks.append(
                        {
                            "text": chunk_text,
                            "page": page_num + 1,
                            "source": os.path.basename(pdf_path),
                        }
                    )
        return chunks

    def ingest_pdf(self, pdf_path: str, company_name: str) -> int:
        chunks = self.extract_text_from_pdf(pdf_path)
        texts = [c["text"] for c in chunks]

        ids = [f"{company_name}_{i}" for i in range(len(chunks))]
        metadatas = [
            {"company": company_name, "page": c["page"], "source": c["source"]}
            for c in chunks
        ]

        self.collection.add(
            ids=ids, documents=texts, metadatas=metadatas
        )

        return len(chunks)

    def ingest_chunks(
        self,
        chunks: List[Dict],
        company_name: str,
        collection_name: str = "company_reports",
    ):
        collection = self.chroma_client.get_or_create_collection(
            name=collection_name
        )

        ids = [f"{company_name}_{i}" for i in range(len(chunks))]
        metadatas = [{"company": company_name} for _ in chunks]

        collection.add(
            ids=ids, documents=[c["text"] for c in chunks], metadatas=metadatas
        )

        self.collection = collection

        return len(chunks)

    def retrieve(
        self, query: str, company_name: str = None, top_k: int = 5
    ) -> List[Dict]:
        query_embedding = self._get_embedding(query)
        
        try:
            if company_name:
                results = self.collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k,
                    where={"company": company_name},
                )
            else:
                results = self.collection.query(
                    query_embeddings=[query_embedding], n_results=top_k
                )
        except Exception as e:
            print(f"Query error: {e}")
            return []

        retrieved = []
        if results and results.get("ids"):
            for i in range(len(results["ids"][0])):
                retrieved.append(
                    {
                        "id": results["ids"][0][i],
                        "content": results["documents"][0][i],
                        "metadata": results["metadatas"][0][i],
                        "distance": results["distances"][0][i]
                        if "distances" in results
                        else 0,
                    }
                )

        return retrieved

    def get_company_chunks(self, company_name: str) -> List[Dict]:
        results = self.collection.get(where={"company": company_name})

        chunks = []
        for i in range(len(results["ids"])):
            chunks.append(
                {
                    "id": results["ids"][i],
                    "text": results["documents"][i],
                    "metadata": results["metadatas"][i],
                }
            )

        return chunks

    def list_companies(self) -> List[str]:
        all_data = self.collection.get()
        companies = set()
        for meta in all_data["metadatas"]:
            if meta and "company" in meta:
                companies.add(meta["company"])
        return list(companies)


def process_all_pdfs(pdfs_dir: str) -> Dict[str, int]:
    rag = RAGEngine()
    results = {}

    for filename in os.listdir(pdfs_dir):
        if filename.lower().endswith(".pdf"):
            pdf_path = os.path.join(pdfs_dir, filename)
            company_name = filename.replace(".pdf", "").strip()

            try:
                chunk_count = rag.ingest_pdf(pdf_path, company_name)
                results[company_name] = chunk_count
                print(f"Processed {company_name}: {chunk_count} chunks")
            except Exception as e:
                print(f"Error processing {filename}: {e}")
                results[company_name] = 0

    return results


if __name__ == "__main__":
    print("Testing RAG Engine with Ollama...")
    rag = RAGEngine()
    print(f"ChromaDB initialized at: {rag.persist_dir}")
    print(f"Collection: {rag.collection.name}")
