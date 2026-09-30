from app.ai.retriever import ChromaRetriever


def test_chroma_retriever_indexing_and_search():
    # Test adding a sample document
    test_docs = [
        "ರಾಗಿ ಬೆಳೆ ಕರ್ನಾಟಕದ ಪ್ರಮುಖ ಆಹಾರ ಬೆಳೆ. GPU-28 ತಳಿ ಬೆಂಕಿ ರೋಗಕ್ಕೆ ನಿರೋಧಕ.",
        "ತೆಂಗಿನ ಮರದಲ್ಲಿ ರೈನೋಸಿರಸ್ ಜೀರುಂಡೆ ನಿಯಂತ್ರಣಕ್ಕೆ ಬೇವಿನ ಹಿಂಡಿ ಬಳಸಿ.",
    ]
    test_metas = [
        {"book": "ರಾಗಿ ಕೈಪಿಡಿ", "page": 2, "file_name": "ragi.pdf"},
        {"book": "ತೋಟಗಾರಿಕೆ", "page": 1, "file_name": "coconut.pdf"},
    ]
    test_ids = ["test_chunk_1", "test_chunk_2"]

    added = ChromaRetriever.add_documents(test_docs, test_metas, test_ids)
    assert added == 2

    # Query search
    results = ChromaRetriever.similarity_search("ರಾಗಿ GPU-28 ತಳಿ", top_k=1)
    assert len(results) >= 1
    assert "book" in results[0]
    assert "page" in results[0]
    assert "text" in results[0]
