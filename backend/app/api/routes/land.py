"""
Land Visualizer, SoilGrids Analysis & Procedural Farm Blueprint Endpoints (Phase 4).

Features:
- Multipart/form-data upload of land photo with GPS coordinates, plot size, shape, water source, and season.
- SoilGrids 2.0 query for real soil properties (pH, clay, sand, silt, organic carbon).
- Rules + RAG crop ranking, soil amendments, and pure Python metric SVG Farm Blueprint generation.
"""

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status

from app.core.logging import get_logger
from app.core.rate_limit import limiter
from app.core.validation import MAX_IMAGE_SIZE_BYTES, read_upload, validate_image_upload
from app.services.land_visualizer_service import LandVisualizerService

logger = get_logger(__name__)

router = APIRouter(prefix="/land", tags=["land-visualizer"])


@router.post(
    "/visualize",
    status_code=status.HTTP_200_OK,
    summary="Analyze empty land soil, retrieve SoilGrids, and generate procedural farm blueprint",
    description="Accepts an image of empty land/soil, GPS coordinates, plot size/shape, water source, and season. Returns visual soil estimate, ISRIC SoilGrids data, climate context, soil remedies, ranked crops, and procedural SVG farm blueprint.",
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
    plot_shape: str = Form(
        default="rectangular", description="Plot geometry ('rectangular', 'square', 'irregular')"
    ),
    water_source: str = Form(
        default="borewell", description="Water supply infrastructure ('borewell', 'pond', 'canal', 'rainfed')"
    ),
    season: str = Form(
        default="auto", description="Agricultural season ('auto', 'kharif', 'rabi', 'summer')"
    ),
):
    """Processes land photo and returns soil report, weather suitability, top crops, and before/after images."""
    image_bytes = await read_upload(file, MAX_IMAGE_SIZE_BYTES)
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
            detail="Land analysis failed.",
        ) from exc
