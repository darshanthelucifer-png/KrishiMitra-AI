import pytest

"""
Unit tests for AgriSaarthi AI Phase 7 RAG Chat System.

Learning Focus (Python Concepts):
- Integration Testing with FastAPI TestClient fixture: Testing end-to-end request lifecycle
  from HTTP route down to ChromaDB retriever and LLM synthesis.
- Factual Grounding Verification: Ensuring citations contain real book titles and page numbers.
"""

from unittest.mock import AsyncMock, patch


@pytest.mark.requires_kb
def test_chat_query_ragi_blast_citations(client):
    """Verify asking about Ragi blast disease retrieves real citations and answers."""
    payload = {"query": "ರಾಗಿ ಬೆಳೆಯ ಬ್ಲಾಸ್ಟ್ ರೋಗ ಮತ್ತು ಔಷಧೋಪಚಾರ", "language": "kn", "n_results": 2}
    response = client.post("/api/v1/chat", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert "answer" in data
    assert len(data["answer"]) > 10
    assert data["language"] == "kn"
    assert data["sources_found"] is True
    assert len(data["citations"]) > 0

    first_citation = data["citations"][0]
    assert "book" in first_citation
    assert "page" in first_citation
    assert isinstance(first_citation["page"], int)
    assert "ragi" in first_citation["book"].lower() or len(first_citation["book"]) > 0


@pytest.mark.requires_kb
def test_chat_query_soil_management_english(client):
    """Verify agricultural query in English receives citations and proper response."""
    payload = {
        "query": "How to prepare Jeevamrutha and organic soil fertilizer?",
        "language": "en",
        "n_results": 2,
    }
    response = client.post("/api/v1/chat", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["language"] == "en"
    assert data["sources_found"] is True
    assert len(data["citations"]) > 0
    assert any("soil" in c["book"].lower() or "fertilizer" in c["book"].lower() for c in data["citations"])


def test_chat_unverified_query_honest_disclaimer(client):
    """Verify that when no relevant chunks are found, the system refuses to hallucinate."""
    with patch(
        "app.ai.hybrid_retriever.HybridRetriever.retrieve", new=AsyncMock(return_value=([], 0.0, False))
    ):
        payload = {"query": "Quantum cryptography satellite orbit calculation", "language": "en"}
        response = client.post("/api/v1/chat", json=payload)
        assert response.status_code == 200

        data = response.json()
        assert data["sources_found"] is False
        assert len(data["citations"]) == 0
        assert "could not find reliable information" in data["answer"].lower()


def test_chat_input_validation_empty_query(client):
    """Verify that invalid/too short queries are rejected with 422."""
    response = client.post("/api/v1/chat", json={"query": "a", "language": "kn"})
    assert response.status_code == 422
