"""
Evaluation Harness for AgriSaarthi AI Grounded RAG Pipeline.
Measures Retrieval Hit-Rate@5, MRR@5, and Context Faithfulness/Recall
against a 50-pair Golden Kannada Q&A benchmark.

Usage:
    # Phase 1 Hybrid Retrieval (Dense BGE-M3 + BM25 + Cross-Encoder Reranker)
    python backend/tests/eval/evaluate_rag.py --pipeline hybrid --output phase1_report.json

    # Baseline Retrieval (Dense ChromaDB only)
    python backend/tests/eval/evaluate_rag.py --pipeline baseline --output baseline_report.json
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

# Ensure backend root is in sys.path
CURRENT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = CURRENT_DIR.parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Force UTF-8 stdout on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from app.ai import embeddings
from app.ai.hybrid_retriever import HybridRetriever
from app.ai.retriever import ChromaRetriever
from app.core.logging import get_logger

logger = get_logger("rag_evaluator")


async def evaluate_query_async(
    item: dict[str, Any],
    top_k: int = 5,
    pipeline: str = "hybrid",
) -> dict[str, Any]:
    """
    Evaluates retrieval for a single golden Kannada Q&A item.
    """
    question = item["question"]
    expected_book = item.get("expected_book", "").strip().lower()
    expected_keywords = item.get("expected_keywords", [])
    category = item.get("category", "general")

    chunks = []
    top_conf = 0.0

    if pipeline == "hybrid":
        try:
            chunks, top_conf, _ = await HybridRetriever.retrieve(
                query=question,
                language="kn",
                top_k=top_k,
            )
        except Exception as exc:
            logger.error(f"Hybrid retrieval failed for '{question[:30]}...': {exc}")
    else:
        try:
            vectors = await embeddings.embed([question])
            chunks = ChromaRetriever.search_by_vector(vectors[0], top_k=top_k) if vectors else []
            top_conf = chunks[0]["score"] if chunks else 0.0
        except Exception as exc:
            logger.error(f"Baseline search failed for '{question[:30]}...': {exc}")

    hit_rank = None
    strict_hit_rank = None
    all_retrieved_text = ""

    for rank, chunk in enumerate(chunks, start=1):
        book_name = (chunk.get("book") or "").strip().lower()
        chunk_text = (chunk.get("text") or "").strip()
        all_retrieved_text += " " + chunk_text

        # Keyword match
        has_keyword = any(kw.lower() in chunk_text.lower() for kw in expected_keywords)
        is_expected_book = expected_book in book_name or book_name in expected_book

        # Broad hit: book matches OR keyword matches
        if (is_expected_book or has_keyword) and hit_rank is None:
            hit_rank = rank

        # Strict hit: book matches AND at least one key term is present
        if is_expected_book and has_keyword and strict_hit_rank is None:
            strict_hit_rank = rank

    # Keyword coverage / faithfulness in top-k context
    matched_kws = [kw for kw in expected_keywords if kw.lower() in all_retrieved_text.lower()]
    kw_coverage = len(matched_kws) / max(len(expected_keywords), 1)

    return {
        "id": item.get("id"),
        "question": question,
        "category": category,
        "expected_book": item.get("expected_book"),
        "expected_keywords": expected_keywords,
        "matched_keywords": matched_kws,
        "keyword_coverage": kw_coverage,
        "chunks_count": len(chunks),
        "hit_at_k": hit_rank is not None,
        "hit_rank": hit_rank,
        "strict_hit_at_k": strict_hit_rank is not None,
        "strict_hit_rank": strict_hit_rank,
        "reciprocal_rank": (1.0 / strict_hit_rank) if strict_hit_rank else 0.0,
        "retrieved_books": [c.get("book") for c in chunks],
        "top_confidence": round(top_conf, 4),
        "top_chunk_snippet": chunks[0].get("text", "")[:120] if chunks else "",
    }


def run_evaluation(
    dataset_path: Path, top_k: int = 5, pipeline: str = "hybrid", output_path: Path | None = None
) -> dict[str, Any]:
    """
    Runs the full evaluation benchmark and prints a formatted report.
    """
    if not dataset_path.exists():
        raise FileNotFoundError(f"Golden dataset not found at: {dataset_path}")

    with open(dataset_path, encoding="utf-8") as f:
        dataset = json.load(f)

    total_queries = len(dataset)
    print("=" * 75)
    print(f"AgriSaarthi AI — RAG Evaluation Harness ({pipeline.upper()} Pipeline)")
    print(f"Dataset: {dataset_path.name} | Total Golden Pairs: {total_queries} | Top-K: {top_k}")
    print("=" * 75)

    # Ensure BM25 is indexed if running hybrid
    if pipeline == "hybrid":
        HybridRetriever.sync_bm25()

    results = []
    category_stats: dict[str, dict[str, Any]] = {}

    for idx, item in enumerate(dataset, start=1):
        eval_res = asyncio.run(evaluate_query_async(item, top_k=top_k, pipeline=pipeline))
        results.append(eval_res)

        cat = eval_res["category"]
        if cat not in category_stats:
            category_stats[cat] = {
                "total": 0,
                "strict_hits": 0,
                "broad_hits": 0,
                "rr_sum": 0.0,
                "cov_sum": 0.0,
            }
        category_stats[cat]["total"] += 1
        if eval_res["strict_hit_at_k"]:
            category_stats[cat]["strict_hits"] += 1
        if eval_res["hit_at_k"]:
            category_stats[cat]["broad_hits"] += 1
        category_stats[cat]["rr_sum"] += eval_res["reciprocal_rank"]
        category_stats[cat]["cov_sum"] += eval_res["keyword_coverage"]

    # Compute aggregate metrics
    strict_hits = sum(1 for r in results if r["strict_hit_at_k"])
    broad_hits = sum(1 for r in results if r["hit_at_k"])
    mrr = sum(r["reciprocal_rank"] for r in results) / total_queries
    avg_coverage = sum(r["keyword_coverage"] for r in results) / total_queries

    strict_hit_rate = (strict_hits / total_queries) * 100.0
    broad_hit_rate = (broad_hits / total_queries) * 100.0

    print(f"\n--- OVERALL METRICS ({pipeline.upper()}) ---")
    print(f"Strict Hit-Rate@{top_k}:      {strict_hit_rate:6.2f}% ({strict_hits}/{total_queries})")
    print(f"Broad Hit-Rate@{top_k}:       {broad_hit_rate:6.2f}% ({broad_hits}/{total_queries})")
    print(f"Mean Reciprocal Rank (MRR@{top_k}): {mrr:6.3f}")
    print(f"Context Keyword Coverage:    {avg_coverage * 100.0:6.2f}%\n")

    print(f"--- PERFORMANCE BY CATEGORY ({pipeline.upper()}) ---")
    print(f"{'Category':<22} | {'Total':<6} | {'Strict Hit@5':<14} | {'MRR@5':<8} | {'Coverage':<8}")
    print("-" * 75)
    for cat, stats in sorted(category_stats.items()):
        cat_strict_pct = (stats["strict_hits"] / stats["total"]) * 100.0
        cat_mrr = stats["rr_sum"] / stats["total"]
        cat_cov = (stats["cov_sum"] / stats["total"]) * 100.0
        print(
            f"{cat:<22} | {stats['total']:<6} | {cat_strict_pct:6.1f}% ({stats['strict_hits']}/{stats['total']}) | {cat_mrr:6.3f}   | {cat_cov:6.1f}%"
        )

    # Misses analysis
    misses = [r for r in results if not r["strict_hit_at_k"]]
    print(f"\n--- MISSED QUERIES ({len(misses)} / {total_queries}) ---")
    for m in misses[:6]:
        print(f"[{m['id']}] Q: {m['question']}")
        print(f"       Expected: {m['expected_book']} | Retrieved: {m['retrieved_books']}")
        print(f"       Top confidence: {m['top_confidence']}")
    if len(misses) > 6:
        print(f"       ... and {len(misses) - 6} more misses.")

    report = {
        "dataset": str(dataset_path),
        "total_queries": total_queries,
        "pipeline": pipeline,
        "top_k": top_k,
        "metrics": {
            "strict_hit_rate_at_k": round(strict_hit_rate, 2),
            "broad_hit_rate_at_k": round(broad_hit_rate, 2),
            "mrr_at_k": round(mrr, 4),
            "avg_keyword_coverage": round(avg_coverage, 4),
        },
        "category_breakdown": {
            cat: {
                "total": s["total"],
                "strict_hit_rate": round((s["strict_hits"] / s["total"]) * 100.0, 2),
                "mrr": round(s["rr_sum"] / s["total"], 4),
                "keyword_coverage": round(s["cov_sum"] / s["total"], 4),
            }
            for cat, s in category_stats.items()
        },
        "query_results": results,
    }

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"\nSaved detailed evaluation report to: {output_path}")

    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate AgriSaarthi AI Grounded RAG retrieval")
    parser.add_argument(
        "--dataset",
        type=str,
        default=str(CURRENT_DIR / "golden_kannada_qa.json"),
        help="Path to golden Kannada QA JSON file",
    )
    parser.add_argument(
        "--pipeline",
        type=str,
        default="hybrid",
        choices=["hybrid", "baseline"],
        help="Retrieval pipeline to evaluate",
    )
    parser.add_argument("--top_k", type=int, default=5, help="Number of retrieved chunks to consider")
    parser.add_argument(
        "--output",
        type=str,
        default=str(CURRENT_DIR / "eval_report_phase1.json"),
        help="Path to save output JSON evaluation report",
    )
    args = parser.parse_args()

    run_evaluation(
        dataset_path=Path(args.dataset),
        top_k=args.top_k,
        pipeline=args.pipeline,
        output_path=Path(args.output),
    )
