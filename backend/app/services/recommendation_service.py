"""
Recommendation Service for AgriSaarthi AI LangGraph agent orchestration.

Learning Focus (Python Concepts):
- Service Layer Pattern: Bridges HTTP routes and DB sessions with the autonomous AI agent.
- Profile Enrichment: Merges persistent farmer profile data (latitude, longitude, preferred crop)
  into dynamic agent execution context.
"""

from typing import Optional
from sqlalchemy.orm import Session

from app.ai.agents.graph import AgriSaarthiAgentGraph
from app.ai.agents.state import AgentState
from app.models.farmer import Farmer
from app.schemas.recommendation import RecommendationRequest, RecommendationResponse, ActionItem
from app.core.logging import get_logger

logger = get_logger(__name__)


class RecommendationService:
    """Coordinates farmer context resolution and LangGraph agent execution."""

    @classmethod
    async def generate_recommendations(
        cls,
        request: RecommendationRequest,
        db: Optional[Session] = None
    ) -> RecommendationResponse:
        """
        Executes the LangGraph recommendation agent:
        1. Resolves farmer coordinates and crop preferences.
        2. Initializes and executes the AgentState DAG.
        3. Formats and validates the RecommendationResponse.
        """
        crop = request.crop or "ragi"
        language = request.language or "kn"
        lat = request.latitude
        lon = request.longitude

        # Enrich from farmer profile if available
        if request.farmer_id and db:
            farmer = db.query(Farmer).filter(Farmer.id == request.farmer_id).first()
            if farmer:
                lat = farmer.latitude or lat
                lon = farmer.longitude or lon
                language = farmer.language or language

        initial_state: AgentState = {
            "farmer_id": request.farmer_id,
            "latitude": lat,
            "longitude": lon,
            "crop": crop,
            "soil_type": request.soil_type or "red_soil",
            "language": language,
            "weather_data": {},
            "adverse_warnings": [],
            "agronomic_advice": [],
            "citations": [],
            "mandi_prices": None,
            "web_sources": [],
            "product_recommendations": [],
            "action_plan": [],
            "summary": "",
            "steps": [],
            "error": None,
        }

        final_state = await AgriSaarthiAgentGraph.run(initial_state)

        # Convert dictionary action items to validated Pydantic ActionItem instances
        actions = [
            ActionItem(
                category=act["category"],
                priority=act["priority"],
                title=act["title"],
                instruction=act["instruction"],
                timing=act["timing"],
                source_book=act.get("source_book"),
                source_page=act.get("source_page"),
            )
            for act in final_state.get("action_plan", [])
        ]

        weather_info = final_state.get("weather_data", {}).get("current", {})

        return RecommendationResponse(
            summary=final_state.get("summary", ""),
            actions=actions,
            weather_summary=weather_info,
            adverse_warnings=final_state.get("adverse_warnings", []),
            citations=final_state.get("citations", []),
            language=language,
            agent_steps=final_state.get("steps", []),
        )
