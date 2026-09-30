"""
Pydantic schemas for AgriSaarthi AI grounded RAG chat system.

Learning Focus (Python Concepts):
- Pydantic BaseModel & Field validation: Ensuring incoming user queries have safe lengths
  and constrained language codes before expensive AI inference.
- Nested schema models: Structuring citations (book title, page number, excerpt) cleanly
  for API consumers and the frontend card renderer.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class Citation(BaseModel):
    """Represents a specific cited passage from an indexed agriculture book."""
    book: str = Field(..., description="Title of the source agriculture book")
    page: int = Field(..., description="Page number where the advice appears")
    excerpt: str = Field(..., description="Relevant text snippet used for the answer")
    score: Optional[float] = Field(default=None, description="Similarity distance or relevance score")
    chunk_id: Optional[str] = Field(default=None, description="Unique chunk identifier in vector database")


class ChatMessage(BaseModel):
    """Individual message in a conversational thread."""
    role: str = Field(..., description="Message author role: 'user' or 'assistant'")
    content: str = Field(..., description="Message text content")


class ChatRequest(BaseModel):
    """Payload sent by farmer when asking a question."""
    query: str = Field(
        ...,
        min_length=2,
        max_length=1000,
        description="Farmer's question in Kannada, Hindi, Telugu, or English",
        examples=["ರಾಗಿ ಬೆಳೆಗೆ ಬ್ಲಾಸ್ಟ್ ರೋಗ ಬಂದರೆ ಯಾವ ಔಷಧ ಸಿಂಪಡಿಸಬೇಕು?"]
    )
    language: str = Field(
        default="kn",
        description="Target response language: 'kn' (Kannada), 'hi' (Hindi), 'te' (Telugu), 'en' (English)"
    )
    farmer_id: Optional[int] = Field(default=None, description="Optional registered farmer profile ID")
    history: Optional[List[ChatMessage]] = Field(default_factory=list, description="Optional conversation history")
    n_results: int = Field(default=3, ge=1, le=5, description="Number of book chunks to retrieve")


class ChatResponse(BaseModel):
    """Grounded advisory response returned to the farmer."""
    answer: str = Field(..., description="Detailed, practical agricultural answer grounded in book citations")
    citations: List[Citation] = Field(default_factory=list, description="List of verified book sources")
    language: str = Field(..., description="Language in which the response is provided")
    sources_found: bool = Field(..., description="Whether relevant book knowledge was found")
    model_used: str = Field(..., description="Identifier of the model or synthesizer used")
    recommended_products: List[dict] = Field(default_factory=list, description="Verified products with direct store links")
    web_sources: List[dict] = Field(default_factory=list, description="Live web search citations if queried")
    mandi_data: Optional[dict] = Field(default=None, description="APMC Mandi market price data if market inquiry")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Confidence score of the retrieved knowledge")
    debug_info: Optional[dict] = Field(default=None, description="Debug information including retrieved chunks and scores when DEBUG_RAG=true")
