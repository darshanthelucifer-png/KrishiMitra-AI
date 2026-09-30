import sys
import os
from pathlib import Path

# Force UTF-8 stdout
if sys.platform == "win32":
    os.environ["PYTHONUTF8"] = "1"
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

import asyncio
from app.core.config import settings
from app.ai.embeddings import EmbeddingService
from app.ai.retriever import ChromaRetriever
from app.ai.hybrid_retriever import HybridRetriever
from app.services.rag_service import RAGService
from app.schemas.chat import ChatRequest

async def main():
    print("=" * 60, flush=True)
    print("STEP 1: EMBEDDING & CHROMADB DIAGNOSTIC", flush=True)
    print("=" * 60, flush=True)
    
    emb_fn = EmbeddingService.get_embedding_function()
    print(f"Configured embedding model: {settings.embedding_model}", flush=True)
    print(f"Embedding function class: {emb_fn.__class__.__name__}", flush=True)
    print(f"SentenceTransformer object: {emb_fn._model}", flush=True)
    print(f"Chroma ONNX default object: {emb_fn._chroma_default}", flush=True)
    
    col = ChromaRetriever.get_collection()
    count = col.count()
    print(f"\nTotal documents in ChromaDB '{col.name}': {count}", flush=True)
    
    data = col.get(include=["metadatas", "documents"])
    docs = data.get("documents", [])
    metas = data.get("metadatas", [])
    ids = data.get("ids", [])
    
    book_counts = {}
    for meta in metas:
        b = meta.get("book", "Unknown")
        book_counts[b] = book_counts.get(b, 0) + 1
    
    print("\nChunks per book in ChromaDB:", flush=True)
    for b, c in book_counts.items():
        print(f"  - {b}: {c} chunks", flush=True)
        
    # Check for tomato in chunks
    tomato_chunks = []
    for i, doc in enumerate(docs):
        if any(w in doc.lower() for w in ["ಟೊಮೆಟೊ", "ತೊಮೆಟೊ", "tomato", "ಟೊಮ್ಯಾಟೊ"]):
            tomato_chunks.append((ids[i], metas[i], doc[:100]))
    print(f"\nTotal chunks mentioning Tomato in ChromaDB: {len(tomato_chunks)}", flush=True)
    for tid, tmeta, tsnip in tomato_chunks:
        print(f"  Found tomato chunk: ID={tid}, Book={tmeta.get('book')}, Page={tmeta.get('page')}", flush=True)
        
    print("\n" + "=" * 60, flush=True)
    print("STEP 2: RETRIEVAL TRACE FOR TOMATO QUERY", flush=True)
    print("=" * 60, flush=True)
    
    query = "ಟೊಮೆಟೊ ಬೆಳೆಗೆ ಬರುವ ಪ್ರಮುಖ ರೋಗಗಳು ಯಾವುವು ಮತ್ತು ಅವುಗಳನ್ನು ಹೇಗೆ ನಿಯಂತ್ರಿಸಬೇಕು?"
    print(f"Query: {query}\n", flush=True)
    
    expanded = await HybridRetriever.expand_queries(query, "kn")
    print(f"Expanded queries: {expanded}\n", flush=True)
    
    retriever = ChromaRetriever.get_instance()
    bm25 = HybridRetriever.get_bm25()
    
    print("--- DENSE SEARCH HITS ---", flush=True)
    for q in expanded:
        print(f"Query: '{q}'", flush=True)
        hits = retriever.search(q, n_results=5)
        for idx, h in enumerate(hits, 1):
            print(f"  [{idx}] Book: {h.get('book')}, Page: {h.get('page')}, Score: {h.get('score')}", flush=True)
            print(f"      Text: {h.get('text', '')[:120].strip()}...", flush=True)
            
    print("\n--- BM25 SEARCH HITS ---", flush=True)
    for q in expanded:
        print(f"Query: '{q}'", flush=True)
        hits = bm25.search(q, top_k=5)
        for idx, h in enumerate(hits, 1):
            print(f"  [{idx}] ID: {h.get('id')}, Book: {h.get('book')}, Page: {h.get('page')}, BM25 Score: {h.get('bm25_score')}", flush=True)
            print(f"      Text: {h.get('text', '')[:120].strip()}...", flush=True)
            
    print("\n--- HYBRID RETRIEVER FINAL OUTPUT ---", flush=True)
    chunks, top_conf, is_conf = await HybridRetriever.retrieve(query, language="kn", top_k=3)
    print(f"Top confidence: {top_conf}, Is confident: {is_conf}, Chunks count: {len(chunks)}", flush=True)
    for idx, c in enumerate(chunks, 1):
        print(f"  [{idx}] ID: {c.get('id') or c.get('chunk_id')}, Book: {c.get('book')}, Page: {c.get('page')}, Rerank Score: {c.get('rerank_score')}", flush=True)
        print(f"      Text: {c.get('text', '')[:120].strip()}...", flush=True)
        
    print("\n--- FULL RAG SERVICE ANSWER CALL ---", flush=True)
    req = ChatRequest(query=query, language="kn", n_results=3)
    resp = await RAGService.answer(req)
    print(f"Model used: {resp.model_used}", flush=True)
    print(f"Sources found: {resp.sources_found}", flush=True)
    print(f"Confidence: {resp.confidence}", flush=True)
    print(f"Citations count: {len(resp.citations)}", flush=True)
    for idx, cite in enumerate(resp.citations, 1):
        print(f"  Citation [{idx}]: Book={cite.book}, Page={cite.page}, Score={cite.score}, ChunkID={cite.chunk_id}", flush=True)
        print(f"     Excerpt: {cite.excerpt[:100]}...", flush=True)
    print(f"\nAnswer snippet (first 300 chars):\n{resp.answer[:300]}...", flush=True)

if __name__ == "__main__":
    asyncio.run(main())
