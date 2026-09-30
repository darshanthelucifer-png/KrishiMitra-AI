"""
Land Visualizer, SoilGrids Analysis & Procedural Farm Blueprint Endpoints (Phase 4).

Features:
- Multipart/form-data upload of land photo with GPS coordinates, plot size, shape, water source, and season.
- SoilGrids 2.0 query for real soil properties (pH, clay, sand, silt, organic carbon).
- Rules + RAG crop ranking, soil amendments, and pure Python metric SVG Farm Blueprint generation.
"""

from fastapi import APIRouter, File, Form, UploadFile, status, HTTPException
from typing import Optional
from app.services.land_visualizer_service import LandVisualizerService
from app.services.blueprint_generator import BlueprintGenerator
from app.schemas.land import FarmBlueprint
from app.core.rate_limit import limiter
from fastapi import Request
from app.core.logging import get_logger
from app.core.validation import validate_image_upload

logger = get_logger(__name__)

router = APIRouter(prefix="/land", tags=["land-visualizer"])


@router.post(
    "/visualize",
    status_code=status.HTTP_200_OK,
    summary="Analyze empty land soil, retrieve SoilGrids, and generate procedural farm blueprint",
    description="Accepts an image of empty land/soil, GPS coordinates, plot size/shape, water source, and season. Returns visual soil estimate, ISRIC SoilGrids data, climate context, soil remedies, ranked crops, and procedural SVG farm blueprint."
)
@limiter.limit("20/minute")
async def analyze_and_visualize_land(
    request: Request,
    file: UploadFile = File(..., description="Photograph of empty farm land or soil"),
    latitude: float = Form(default=12.9716, description="GPS Latitude of the farm"),
    longitude: float = Form(default=77.5946, description="GPS Longitude of the farm"),
    language: str = Form(default="kn", description="Target language ('kn', 'hi', 'te', 'en')"),
    selected_crop_idx: int = Form(default=0, description="Index of chosen crop to simulate (0, 1, 2)"),
    plot_size_acres: float = Form(default=2.0, description="Plot size in acres (0.25 to 50.0)"),
    plot_shape: str = Form(default="rectangular", description="Plot geometry ('rectangular', 'square', 'irregular')"),
    water_source: str = Form(default="borewell", description="Water supply infrastructure ('borewell', 'pond', 'canal', 'rainfed')"),
    season: str = Form(default="auto", description="Agricultural season ('auto', 'kharif', 'rabi', 'summer')")
):
    """Processes land photo and returns soil report, weather suitability, top crops, and before/after images."""
    image_bytes = await file.read()
    validate_image_upload(image_bytes, file.content_type)

    try:
        report = await LandVisualizerService.analyze_and_simulate(
            image_bytes=image_bytes,
            latitude=latitude,
            longitude=longitude,
            language=language,
            selected_crop_idx=selected_crop_idx,
            plot_size_acres=plot_size_acres,
            plot_shape=plot_shape,
            water_source=water_source,
            season=season,
        )
        return report
    except Exception as exc:
        logger.error(f"Land visualizer failed: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating land simulation: {str(exc)}"
        )


@router.post(
    "/blueprint",
    response_model=FarmBlueprint,
    status_code=status.HTTP_200_OK,
    summary="Generate pure Python metric Farm Blueprint SVG directly",
    description="Generates a strictly measured vector SVG layout and non-overlapping partitions based on plot size, shape, water source, and crops."
)
@limiter.limit("30/minute")
async def generate_farm_blueprint(
    request: Request,
    plot_size_acres: float = Form(default=2.0, description="Plot size in acres"),
    plot_shape: str = Form(default="rectangular", description="Plot geometry ('rectangular', 'square', 'irregular')"),
    water_source: str = Form(default="borewell", description="Water supply infrastructure ('borewell', 'pond', 'canal', 'rainfed')"),
    primary_crop: str = Form(default="Finger Millet (Ragi)", description="Primary staple crop"),
    secondary_crop: str = Form(default="Red Gram / Pigeon Pea", description="Intercrop or legume pulses"),
    language: str = Form(default="kn", description="Target language ('kn', 'hi', 'te', 'en')"),
):
    """Generates pure Python metric SVG Farm Blueprint with engineering legend."""
    try:
        blueprint = BlueprintGenerator.generate_blueprint(
            plot_size_acres=plot_size_acres,
            plot_shape=plot_shape,
            water_source=water_source,
            primary_crop=primary_crop,
            secondary_crop=secondary_crop,
            language=language
        )
        return blueprint
    except Exception as exc:
        logger.error(f"Blueprint generation failed: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating farm blueprint: {str(exc)}"
        )
