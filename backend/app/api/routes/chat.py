"""
Chat and RAG Query Endpoints for AgriSaarthi AI.

Learning Focus (Python Concepts):
- Thin Controller Pattern: The HTTP route handles input validation (Pydantic)
  and delegates business orchestration to the service layer.
- Asynchronous Request Handling: Enables high-concurrency non-blocking I/O in FastAPI.
"""

from fastapi import APIRouter, Request, status

from app.core.logging import get_logger
from app.core.rate_limit import limiter
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag_service import RAGService

logger = get_logger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post(
    "",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Ask AgriSaarthi AI grounded agricultural questions",
    description="Submits farmer question in Kannada/Hindi/Telugu/English, performs vector retrieval from Kannada books, and returns grounded answer with book/page citations.",
)
@limiter.limit("30/minute")
async def ask_chat(request: Request, payload: ChatRequest) -> ChatResponse:
    """Answers farmer agricultural questions with book-level source grounding (rate limited: 30/min)."""
    return await RAGService.answer(payload)
