#!/usr/bin/env python3
"""
用户上传PDF解析脚本
使用MinerU(magic_pdf)解析PDF并转换为Markdown格式
"""

import os
import sys
import tempfile
from typing import List, Dict, Any

try:
    from magic_pdf.data.schemas.schema import ModelResult
    from magic_pdf.overall_pipeline import PipeMode
    from magic_pdf.data_reader_writer import ByteStream
    MAGIC_PDF_AVAILABLE = True
except ImportError:
    MAGIC_PDF_AVAILABLE = False
    print("警告: magic_pdf未安装，PDF解析功能不可用")
    print("请运行: pip install magic-pdf")


def parse_pdf_with_mineru(pdf_path: str, output_dir: str = "./uploads/parsed") -> Dict[str, Any]:
    """
    使用MinerU解析PDF文件
    
    Args:
        pdf_path: PDF文件路径
        output_dir: 输出目录
        
    Returns:
        包含解析结果的字典
    """
    if not MAGIC_PDF_AVAILABLE:
        return {
            "success": False,
            "error": "magic_pdf未安装",
            "markdown": "",
            "text": ""
        }
    
    try:
        os.makedirs(output_dir, exist_ok=True)
        
        pdf_filename = os.path.basename(pdf_path)
        output_markdown = os.path.join(output_dir, pdf_filename.replace(".pdf", ".md"))
        
        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()
        
        pdf_stream = ByteStream(pdf_bytes)
        
        from magic_pdf.overall_pipeline import OverallPipeline
        
        pipeline = OverallPipeline()
        
        result = pipeline(pdf_stream, f"{pdf_filename}")
        
        if isinstance(result, dict):
            markdown_content = result.get("markdown", "")
            text_content = result.get("text", "")
        elif hasattr(result, 'markdown'):
            markdown_content = result.markdown
            text_content = result.text if hasattr(result, 'text') else markdown_content
        else:
            markdown_content = str(result)
            text_content = markdown_content
        
        with open(output_markdown, "w", encoding="utf-8") as f:
            f.write(markdown_content)
        
        return {
            "success": True,
            "pdf_path": pdf_path,
            "markdown_path": output_markdown,
            "markdown": markdown_content,
            "text": text_content,
            "chunks": chunk_text(text_content)
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "markdown": "",
            "text": ""
        }


def parse_pdf_simple(pdf_path: str) -> Dict[str, Any]:
    """
    简单的PDF解析（使用pypdf作为后备方案）
    """
    try:
        import pypdf
        
        text_parts = []
        reader = pypdf.PdfReader(pdf_path)
        
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)
        
        full_text = "\n\n".join(text_parts)
        
        return {
            "success": True,
            "pdf_path": pdf_path,
            "text": full_text,
            "chunks": chunk_text(full_text),
            "method": "pypdf"
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "text": "",
            "chunks": []
        }


def chunk_text(text: str, chunk_size: int = 500) -> List[Dict[str, Any]]:
    """将文本分块"""
    chunks = []
    lines = text.split("\n")
    current_chunk = []
    current_len = 0
    
    for line in lines:
        current_chunk.append(line)
        current_len += len(line)
        
        if current_len >= chunk_size and current_chunk:
            chunks.append({
                "text": " ".join(current_chunk),
                "source": "pdf"
            })
            current_chunk = []
            current_len = 0
    
    if current_chunk:
        chunks.append({
            "text": " ".join(current_chunk),
            "source": "pdf"
        })
    
    return chunks


def parse_pdf(pdf_path: str) -> Dict[str, Any]:
    """
    主解析函数
    优先使用MinerU，如果失败则使用pypdf
    """
    if MAGIC_PDF_AVAILABLE:
        result = parse_pdf_with_mineru(pdf_path)
        if result["success"]:
            return result
    
    return parse_pdf_simple(pdf_path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python pdf_parser.py <pdf文件路径>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    if not os.path.exists(pdf_path):
        print(f"错误: 文件不存在 {pdf_path}")
        sys.exit(1)
    
    print(f"正在解析: {pdf_path}")
    
    result = parse_pdf(pdf_path)
    
    if result["success"]:
        print(f"\n✓ 解析成功")
        print(f"方法: {result.get('method', 'mineru')}")
        print(f"文本长度: {len(result['text'])} 字符")
        print(f"分块数量: {len(result['chunks'])}")
        
        output_md = pdf_path.replace(".pdf", "_parsed.md")
        with open(output_md, "w", encoding="utf-8") as f:
            f.write(result.get("markdown", result["text"]))
        print(f"已保存: {output_md}")
    else:
        print(f"\n✗ 解析失败: {result.get('error')}")
