"""
One-off PDF Ingestion Script for AgriSaarthi AI RAG Vector Pipeline.
Parses PDFs from data/books/, chunks text with overlap, generates embeddings,
and stores in persistent local ChromaDB with book title and page metadata.

Learning Focus (Python Concepts):
- Pathlib (Path object): Cross-platform, object-oriented filesystem path manipulation.
- Generators and Iteration: Streaming chunk processing to minimize RAM usage.
- Vector Embeddings & Indexing: Converting raw agricultural text into dense vector space
  for semantic similarity retrieval.
"""

import sys
from pathlib import Path

# Add backend directory to sys.path so app modules import cleanly
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.ai.retriever import ChromaRetriever
from app.core.logging import configure_logging, get_logger
from app.utils.file_utils import extract_pdf_pages
from app.ai.hybrid_retriever import HybridRetriever
from app.utils.text_utils import chunk_text, extract_metadata_tags

configure_logging()
logger = get_logger("ingest_books")

BASE_DIR = BACKEND_DIR.parent
BOOKS_DIR = BASE_DIR / "data" / "books"


def ingest_books(books_dir: Path = BOOKS_DIR) -> int:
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

    print("\nResetting old ChromaDB collection to purge invalid or corrupt chunks...")
    ChromaRetriever.reset_collection()

    print("\nIndexing clean Kannada text into persistent ChromaDB collection...")
    # Add documents in batches of 50 to maintain optimal memory
    batch_size = 50
    total_chunks = len(all_docs)

    for i in range(0, total_chunks, batch_size):
        end_idx = min(i + batch_size, total_chunks)
        ChromaRetriever.add_documents(
            documents=all_docs[i:end_idx],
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

    # Verification similarity search
    test_query = "ರಾಗಿ ಬೆಂಕಿ ರೋಗ ನಿಯಂತ್ರಣ"
    print("\nTesting Similarity Retrieval from ChromaDB...")
    results = ChromaRetriever.similarity_search(test_query, top_k=2)
    for idx, r in enumerate(results, 1):
        print(f"  Match {idx}: [{r['book']}, Page {r['page']}] (Score: {r['score']})")
        clean_snip = r['text'][:100].replace('\n', ' ')
        safe_snippet = clean_snip.encode('ascii', errors='backslashreplace').decode('ascii')
        print(f"    Snippet: {safe_snippet}...")

    return total_chunks


if __name__ == "__main__":
    ingest_books()
