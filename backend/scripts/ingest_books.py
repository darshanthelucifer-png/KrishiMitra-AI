"""Rebuilds the knowledge base from data/books/*.pdf.

Drops the collection, chunks every page (~350 tokens, 15% overlap), removes duplicate chunks by
content hash, embeds with bge-m3 through the HF API (stops if unavailable: no fallback vectors),
checks the vector size, then rebuilds BM25.

    python scripts/ingest_books.py
"""

import asyncio
import hashlib
import sys
from pathlib import Path

# Add backend directory to sys.path so app modules import cleanly
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.ai import embeddings
from app.ai.hybrid_retriever import HybridRetriever
from app.ai.retriever import ChromaRetriever
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.utils.file_utils import extract_pdf_pages
from app.utils.text_utils import chunk_text, extract_metadata_tags

configure_logging()
logger = get_logger("ingest_books")

BASE_DIR = BACKEND_DIR.parent
BOOKS_DIR = BASE_DIR / "data" / "books"


async def ingest_books(books_dir: Path = BOOKS_DIR) -> int:
    """
    Ingests all PDF books from books_dir into ChromaDB.
    Returns the total number of chunks successfully indexed.
    """
    if not books_dir.exists():
        logger.error(f"Books directory not found: {books_dir}")
        return 0

    pdf_files = list(books_dir.glob("*.pdf"))
    if not pdf_files:
        logger.warning(f"No PDF files found in {books_dir}")
        return 0

    print("=" * 65)
    print(f"AgriSaarthi AI — Ingesting {len(pdf_files)} Agricultural PDF Books")
    print(f"Books directory: {books_dir}")
    print("=" * 65)

    all_docs: list[str] = []
    all_metadatas: list[dict] = []
    all_ids: list[str] = []

    total_pages = 0
    seen_hashes: set[str] = set()
    duplicates = 0

    for pdf_path in pdf_files:
        print(f"\nProcessing book: {pdf_path.name}")
        pages = extract_pdf_pages(pdf_path)
        total_pages += len(pages)
        print(f"  Extracted {len(pages)} pages.")

        for page_data in pages:
            page_num = page_data["page"]
            book_name = page_data["book"]
            file_name = page_data["file_name"]
            page_text = page_data["text"]

            chunk_idx = 0
            for chunk in chunk_text(page_text, target_tokens=350, overlap_pct=0.15):
                digest = hashlib.sha1(" ".join(chunk.split()).encode("utf-8")).hexdigest()
                if digest in seen_hashes:
                    duplicates += 1
                    continue
                seen_hashes.add(digest)
                chunk_id = f"{pdf_path.stem}_p{page_num}_c{chunk_idx}"
                all_docs.append(chunk)

                # Extract rich domain metadata
                tag_info = extract_metadata_tags(chunk, book_name)
                all_metadatas.append(
                    {
                        "book": book_name,
                        "page": page_num,
                        "file_name": file_name,
                        "crop_tags": tag_info["crop_tags"],
                        "topic": tag_info["topic"],
                    }
                )
                all_ids.append(chunk_id)
                chunk_idx += 1

    print(f"Skipped {duplicates} duplicate chunks.")
    print(f"Embedding {len(all_docs)} chunks with {settings.embedding_model} ...")
    vectors = await embeddings.embed(all_docs)
    if vectors is None:
        print("ERROR: embedding model unavailable (check HF_TOKEN permissions). Nothing was changed.")
        return 0
    if any(len(v) != settings.embedding_dim for v in vectors):
        raise SystemExit("embedding dimension mismatch")

    print("Dropping old collection and indexing ...")
    ChromaRetriever.reset_collection()
    batch_size = 50
    total_chunks = len(all_docs)
    for i in range(0, total_chunks, batch_size):
        end_idx = min(i + batch_size, total_chunks)
        ChromaRetriever.add_documents(
            documents=all_docs[i:end_idx],
            embeddings=vectors[i:end_idx],
            metadatas=all_metadatas[i:end_idx],
            ids=all_ids[i:end_idx],
        )
        print(f"  Indexed chunks {i + 1} to {end_idx} of {total_chunks}")

    print("\nBuilding sparse BM25 keyword index...")
    bm25_count = HybridRetriever.sync_bm25()
    print(f"  BM25 Indexed Chunks   : {bm25_count}")

    print("\n" + "=" * 65)
    print("INGESTION COMPLETED SUCCESSFULLY!")
    print(f"  Total Books Processed : {len(pdf_files)}")
    print(f"  Total Pages Extracted : {total_pages}")
    print(f"  Total Chunks Indexed  : {total_chunks}")
    print(f"  ChromaDB Total Chunks : {ChromaRetriever.count()}")
    print(f"  BM25 Total Chunks     : {bm25_count}")
    print("=" * 65)

    return total_chunks


if __name__ == "__main__":
    asyncio.run(ingest_books())
