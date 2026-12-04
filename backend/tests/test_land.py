"""
Phase 4 Unit Tests: Land-photo analysis, SoilGrids 2.0 integration,
Soil remedies, and Procedural Metric Farm Blueprint SVG generation.
"""

import io

import pytest
from PIL import Image, ImageDraw

from app.schemas.land import FarmBlueprint, SoilGridsData
from app.services.blueprint_generator import BlueprintGenerator
from app.services.land_visualizer_service import LandVisualizerService
from app.services.soilgrids_service import SoilGridsService


def create_synthetic_land_image() -> bytes:
    """Creates a mock land photo with soil and sky for testing."""
    buf = io.BytesIO()
    img = Image.new("RGB", (720, 540), (145, 80, 55))  # Red loam
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 720, 180], fill=(135, 206, 235))  # Sky
    for y in range(180, 540, 25):
        draw.line([0, y, 720, y], fill=(120, 65, 45), width=2)
    img.save(buf, format="JPEG")
    return buf.getvalue()


@pytest.mark.asyncio
async def test_soilgrids_service_baseline():
    """Verifies SoilGrids service returns structured soil physical & chemical data."""
    # Bengaluru coordinates
    data = await SoilGridsService.get_soil_properties(latitude=12.9716, longitude=77.5946)
    assert isinstance(data, SoilGridsData)
    assert 4.0 <= data.ph_h2o <= 9.0
    assert 5.0 <= data.clay_pct <= 70.0
    assert 10.0 <= data.sand_pct <= 90.0
    assert 5.0 <= data.silt_pct <= 70.0
    assert data.organic_carbon_g_kg > 0.0


def test_blueprint_generator_metrics_and_svg():
    """Verifies that BlueprintGenerator produces strict metric partitions without hallucinations."""
    acres = 2.5
    blueprint: FarmBlueprint = BlueprintGenerator.generate_blueprint(
        plot_size_acres=acres,
        plot_shape="rectangular",
        water_source="borewell",
        primary_crop="Finger Millet (Ragi)",
        secondary_crop="Red Gram / Pigeon Pea",
        language="kn",
    )

    assert blueprint.total_area_acres == acres
    assert blueprint.total_area_m2 == pytest.approx(acres * 4046.86, rel=1e-2)
    assert blueprint.plot_width_m > 0
    assert blueprint.plot_length_m > 0

    # Verify partitions stay within plot boundaries
    for zone in blueprint.zones:
        if zone.zone_type != "boundary_trees":
            assert zone.x_m >= 0, f"Zone {zone.zone_id} x_m < 0"
            assert zone.y_m >= 0, f"Zone {zone.zone_id} y_m < 0"
            assert (
                zone.x_m + zone.width_m <= blueprint.plot_width_m + 0.5
            ), f"Zone {zone.zone_id} exceeds width"
            assert (
                zone.y_m + zone.length_m <= blueprint.plot_length_m + 0.5
            ), f"Zone {zone.zone_id} exceeds length"

    # Verify SVG structure
    assert "<svg" in blueprint.svg_blueprint
    assert "</svg>" in blueprint.svg_blueprint
    assert "AGRONOMIC SPECIFICATIONS" in blueprint.svg_blueprint
    assert "TRACTOR ROADWAY" in blueprint.svg_blueprint
    assert blueprint.svg_data_url.startswith("data:image/svg+xml;base64,")


def test_soil_remedies_acidic_and_sodic():
    """Verifies correct mineral and organic amendments are triggered for constrained soils."""
    # Acidic soil
    acidic_soil = SoilGridsData(
        source="Test Acidic",
        ph_h2o=5.2,
        clay_pct=20.0,
        sand_pct=60.0,
        silt_pct=20.0,
        organic_carbon_g_kg=4.5,
        is_live_api=False,
    )
    remedies = LandVisualizerService._generate_soil_remedies(acidic_soil, language="en")
    remedy_texts = " ".join([r.action + " " + r.condition for r in remedies]).lower()
    assert "lime" in remedy_texts or "dolomite" in remedy_texts
    assert "organic" in remedy_texts or "fym" in remedy_texts

    # Sodic soil
    sodic_soil = SoilGridsData(
        source="Test Sodic",
        ph_h2o=8.5,
        clay_pct=40.0,
        sand_pct=30.0,
        silt_pct=30.0,
        organic_carbon_g_kg=7.0,
        is_live_api=False,
    )
    sodic_remedies = LandVisualizerService._generate_soil_remedies(sodic_soil, language="en")
    sodic_texts = " ".join([r.action + " " + r.condition for r in sodic_remedies]).lower()
    assert "gypsum" in sodic_texts


@pytest.mark.asyncio
async def test_full_land_analysis_pipeline():
    """End-to-end test of the complete Phase 4 land visualizer pipeline."""
    image_bytes = create_synthetic_land_image()
    res = await LandVisualizerService.analyze_and_simulate(
        image_bytes=image_bytes,
        latitude=12.9716,
        longitude=77.5946,
        language="kn",
        plot_size_acres=3.0,
        plot_shape="rectangular",
        water_source="borewell",
    )

    # 1. Visual appraisal must be explicitly labeled as estimate
    visual = res["visual_estimate"]
    assert visual["is_estimate"] is True
    assert (
        "ಗಮನಿಸಿ" in visual["soil_test_recommendation"]
        or "ಮಣ್ಣು ಪರೀಕ್ಷೆ" in visual["soil_test_recommendation"]
    )

    # 2. Real SoilGrids data
    soil = res["soil_data"]
    assert "ph_h2o" in soil
    assert "clay_pct" in soil
    assert "organic_carbon_g_kg" in soil

    # 3. Micro-climate
    climate = res["climate"]
    assert "temperature_range" in climate
    assert "season" in climate

    # 4. Corrective Soil Remedies
    remedies = res["soil_remedies"]
    assert len(remedies) >= 1

    # 5. Ranked crops
    ranked = res["ranked_crops"]
    assert len(ranked) == 3
    assert ranked[0]["rank"] == 1
    assert "spacing" in ranked[0]
    assert "fertilizer_schedule" in ranked[0]
    assert "irrigation_needs" in ranked[0]

    # 6. Farm Blueprint
    blueprint = res["blueprint"]
    assert blueprint["total_area_acres"] == 3.0
    assert "<svg" in blueprint["svg_blueprint"]
    assert blueprint["svg_data_url"].startswith("data:image/svg+xml;base64,")

    # 7. Decorative simulation clearly present
    assert res["decorative_illustration_url"].startswith("data:image/jpeg;base64,")

    # 8. Transparency & disclaimers
    assert len(res["assumptions"]) >= 3
    assert len(res["sources_cited"]) == 2  # only the services whose data is really fetched
    assert "ಗಮನಿಸಿ" in res["disclaimer"]


def test_land_report_never_shows_unsourced_money_or_citations(client):
    buf = io.BytesIO()
    Image.new("RGB", (200, 200), (150, 100, 60)).save(buf, "JPEG")
    body = client.post(
        "/api/v1/land/visualize",
        files={"file": ("soil.jpg", buf.getvalue(), "image/jpeg")},
        data={"latitude": "15.36", "longitude": "75.12", "language": "en"},
    ).text
    assert "₹" not in body and "profit" not in body.lower()
    assert "University of Agricultural Sciences" not in body
