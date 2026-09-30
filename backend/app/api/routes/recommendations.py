"""
Recommendation API routes for AgriSaarthi AI LangGraph agent.

Learning Focus (Python Concepts):
- Dependency Injection with SQLAlchemy Session: Passing DB sessions cleanly
  using FastAPI's `Depends(get_db_session)`.
- Reusable Context Routing: Supporting both ad-hoc GPS requests and saved farmer profile lookups.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db_session
from app.core.rate_limit import limiter
from app.models.farmer import Farmer
from app.schemas.recommendation import RecommendationRequest, RecommendationResponse
from app.services.recommendation_service import RecommendationService
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.post(
    "",
    response_model=RecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get autonomous multi-tool farming recommendations",
    description="Executes the LangGraph agent to synthesize real-time weather risks and grounded agriculture literature into a prioritized action plan."
)
@limiter.limit("20/minute")
async def get_recommendations(
    request: Request,
    payload: RecommendationRequest,
    db: Session = Depends(get_db_session)
) -> RecommendationResponse:
    """Executes the LangGraph agent for the specified coordinates and crop (rate limited: 20/min)."""
    return await RecommendationService.generate_recommendations(payload, db=db)


@router.get(
    "/farmer/{farmer_id}",
    response_model=RecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get personalized recommendations for registered farmer",
    description="Loads farmer coordinates and preferred language from the database and runs the LangGraph agent."
)
@limiter.limit("20/minute")
async def get_farmer_recommendations(
    request: Request,
    farmer_id: int,
    db: Session = Depends(get_db_session)
) -> RecommendationResponse:
    """Loads farmer profile and generates tailored farm action plan."""
    farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Farmer with ID {farmer_id} not found."
        )

    request = RecommendationRequest(
        latitude=farmer.latitude or 12.9716,
        longitude=farmer.longitude or 77.5946,
        crop="ragi",
        language=farmer.language or "kn",
        farmer_id=farmer.id,
    )
    return await RecommendationService.generate_recommendations(request, db=db)
