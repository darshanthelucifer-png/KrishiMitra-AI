"""
Unit tests for AgriSaarthi AI LangGraph multi-tool recommendation agent.

Learning Focus (Python Concepts):
- Multi-node State Graph Testing: Validating that all nodes (weather, agronomy, synthesis)
  execute sequentially and modify the state accurately.
- Mocking External Sensor Signals: Simulating weather signals and verifying
  that the agent dynamically elevates priority to 'urgent' and alters farm advice.
"""

from unittest.mock import patch, AsyncMock
from app.models.farmer import Farmer

MOCK_WEATHER_TOOL_DATA = {
    "current": {"temperature": 27.0, "humidity": 65, "weather_description": "Clear", "wind_speed": 10.0},
    "daily_summary": {"max_temp": 30.0, "min_temp": 20.0, "precip_sum": 0.0, "precip_prob": 15},
    "adverse_warnings": [],
    "location_name": "Bengaluru Rural, Karnataka",
    "success": True,
}


def test_recommendations_agent_execution_success(client):
    """Verify end-to-end execution of LangGraph agent via POST endpoint."""
    with patch("app.ai.agents.graph.weather_tool", new_callable=AsyncMock) as mock_weather:
        mock_weather.return_value = MOCK_WEATHER_TOOL_DATA
        
        payload = {
            "latitude": 12.9716,
            "longitude": 77.5946,
            "crop": "ragi",
            "soil_type": "red_soil",
            "language": "kn"
        }
        response = client.post("/api/v1/recommendations", json=payload)
        assert response.status_code == 200

        data = response.json()
        assert "summary" in data
        assert len(data["summary"]) > 10
        assert "actions" in data
        assert len(data["actions"]) >= 3
        assert data["language"] == "kn"

        # Verify agent audit trail
        assert "agent_steps" in data
        steps = data["agent_steps"]
        assert any("weather_node" in s for s in steps)
        assert any("agronomy_node" in s for s in steps)
        assert any("synthesis_node" in s for s in steps)

        # Check action items structure
        for action in data["actions"]:
            assert "category" in action
            assert "priority" in action
            assert "title" in action
            assert "instruction" in action
            assert "timing" in action


def test_recommendations_adverse_weather_escalation(client):
    """Verify that detected adverse weather escalates to urgent priority action."""
    mock_adverse_weather = {
        "current": {"temperature": 28.0, "humidity": 85, "weather_description": "Thunderstorm", "wind_speed": 42.0},
        "daily_summary": {"max_temp": 29.0, "min_temp": 21.0, "precip_sum": 45.0, "precip_prob": 90},
        "adverse_warnings": [
            {
                "warning_type": "Heavy Rain",
                "recommendation": "Postpone all fertilizer and pesticide spraying; clear field drainage channels.",
                "forecast_hours_ahead": 24
            }
        ],
        "location_name": "Mysuru Farm",
        "success": True,
    }

    with patch("app.ai.agents.graph.weather_tool", new_callable=AsyncMock) as mock_weather:
        mock_weather.return_value = mock_adverse_weather
        
        payload = {
            "latitude": 12.2958,
            "longitude": 76.6394,
            "crop": "paddy",
            "language": "en"
        }
        response = client.post("/api/v1/recommendations", json=payload)
        assert response.status_code == 200

        data = response.json()
        assert len(data["adverse_warnings"]) > 0

        # Check for urgent weather alert
        urgent_actions = [a for a in data["actions"] if a["priority"] == "urgent"]
        assert len(urgent_actions) >= 1
        assert "HEAVY RAIN" in urgent_actions[0]["title"]
        assert "drainage" in urgent_actions[0]["instruction"].lower()


def test_farmer_profile_recommendations(client, db_session):
    """Verify recommendations tailored to a registered farmer's profile in the database."""
    with patch("app.ai.agents.graph.weather_tool", new_callable=AsyncMock) as mock_weather:
        mock_weather.return_value = MOCK_WEATHER_TOOL_DATA

        farmer = Farmer(
            name="Basavaraj Patil",
            phone="9876500001",
            language="kn",
            latitude=13.3409,
            longitude=74.7421
        )
        db_session.add(farmer)
        db_session.commit()
        db_session.refresh(farmer)

        response = client.get(f"/api/v1/recommendations/farmer/{farmer.id}")
        assert response.status_code == 200

        data = response.json()
        assert data["language"] == "kn"
        assert len(data["actions"]) > 0


def test_farmer_profile_not_found(client):
    """Verify 404 response for non-existent farmer ID."""
    response = client.get("/api/v1/recommendations/farmer/999999")
    assert response.status_code == 404
