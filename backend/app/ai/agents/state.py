"""
Agent state definition for AgriSaarthi AI LangGraph multi-tool architecture (Phase 6).

Learning Focus (Python Concepts):
- TypedDict & State Machines: In LangGraph, agent state is passed from node to node
  as an immutable or incrementally updated dictionary. TypedDict provides compile-time
  type safety and autocomplete without the instantiation overhead of classes.
- Audit Logging: Tracking node execution history in the state (`steps`) allows full
  observability into how the agent arrived at its recommendation.
"""

from typing import TypedDict, List, Dict, Any, Optional


class AgentState(TypedDict):
    """The central state dictionary passed between LangGraph nodes."""
    farmer_id: Optional[int]
    latitude: float
    longitude: float
    crop: str
    soil_type: str
    language: str
    
    # Tool outputs
    weather_data: Dict[str, Any]
    adverse_warnings: List[Dict[str, Any]]
    agronomic_advice: List[Dict[str, Any]]
    citations: List[Dict[str, Any]]
    mandi_prices: Optional[Dict[str, Any]]
    web_sources: List[Dict[str, Any]]
    product_recommendations: List[Dict[str, Any]]
    
    # Synthesizer outputs
    action_plan: List[Dict[str, Any]]
    summary: str
    steps: List[str]
    error: Optional[str]
