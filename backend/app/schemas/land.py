"""
Pydantic schemas for AgriSaarthi AI Land Photo to Farm Plan (Blueprint) Pipeline (Phase 4).
Includes visual photo estimates, ISRIC SoilGrids data, climate context,
agronomic crop ranking, soil amendments, and SVG farm blueprint geometry.
"""

from pydantic import BaseModel, Field


class VisualSoilEstimate(BaseModel):
    """Visual appraisal of field land photo (strictly labeled as an estimate)."""

    soil_color_texture: str = Field(
        ..., description="Visible soil color and surface texture (e.g. Red sandy loam)"
    )
    visible_vegetation: str = Field(..., description="Observed stubble, weeds, or past crop residues")
    slope_terrain: str = Field(
        ..., description="Slope and terrain morphology (e.g. Gentle slope 1-2%, flat terrace)"
    )
    waterlogging_or_cracks: str = Field(..., description="Surface cracks, soil drying, or water stagnation")
    nearby_water_or_trees: str = Field(..., description="Boundary trees, hedgerows, or nearby water channels")
    is_estimate: bool = Field(default=True, description="Strict flag confirming this is an AI estimate")
    confidence_score: float = Field(default=0.88, ge=0.0, le=1.0, description="Visual appraisal confidence")
    soil_test_recommendation: str = Field(
        default="ಗಮನಿಸಿ: ಈ ಚಿತ್ರ ವಿಶ್ಲೇಷಣೆಯು ಕೇವಲ ಅಂದಾಜು. ಖಚಿತ ಪೋಷಕಾಂಶಗಳಿಗಾಗಿ ಪ್ರಯೋಗಾಲಯದ ಮಣ್ಣು ಪರೀಕ್ಷೆ (Soil Health Card) ಮಾಡಿಸುವುದು ಕಡ್ಡಾಯವಾಗಿದೆ.",
        description="Mandatory advisory to perform laboratory soil test for confirmation.",
    )


class SoilGridsData(BaseModel):
    """Real soil physical & chemical data retrieved by coordinates from ISRIC SoilGrids 2.0."""

    source: str = Field(default="ISRIC SoilGrids 2.0 (Open Data, Zero-Key)", description="Data provider")
    ph_h2o: float = Field(..., description="Soil pH in H2O (0-30cm depth)")
    clay_pct: float = Field(..., description="Clay fraction percentage (0-2 µm)")
    sand_pct: float = Field(..., description="Sand fraction percentage (50-2000 µm)")
    silt_pct: float = Field(..., description="Silt fraction percentage (2-50 µm)")
    organic_carbon_g_kg: float = Field(..., description="Soil organic carbon in g/kg")
    is_live_api: bool = Field(
        default=True, description="Whether live API call succeeded or regional fallback used"
    )


class ClimateContext(BaseModel):
    """Climatic and seasonal context retrieved from Open-Meteo."""

    location: str = Field(..., description="Geographical agricultural zone name")
    season: str = Field(..., description="Current agricultural season (Kharif, Rabi, Summer/Zaid)")
    temperature_range: str = Field(..., description="Observed/Forecasted temperature range (°C)")
    annual_rainfall_mm: float = Field(..., description="Average annual/seasonal precipitation in mm")
    rainfall_trend: str = Field(
        ..., description="Recent precipitation pattern (e.g. Normal, Deficit, Excess)"
    )
    source: str = Field(default="Open-Meteo Climate & Weather API", description="Climate provider")


class SoilRemedy(BaseModel):
    """Corrective agronomic intervention for deficient or problematic soil."""

    condition: str = Field(
        ..., description="Identified soil constraint (e.g. Soil Acidity, Low Organic Carbon)"
    )
    action: str = Field(..., description="Recommended amendment (e.g. Agricultural Lime, Green Manuring)")
    dosage: str = Field(..., description="Recommended application rate per acre")
    method: str = Field(..., description="Application method and timing")
    category: str = Field(..., description="Category: 'organic', 'mineral', 'cover_crop'")


class CropPlanRecommendation(BaseModel):
    """Ranked crop option tailored to soil physics, climate, and water availability."""

    rank: int = Field(..., description="Recommendation ranking (1, 2, 3)")
    crop: str = Field(..., description="Crop name in English")
    localized_name: str = Field(..., description="Crop name in regional language")
    suitability_score: float = Field(..., ge=0.0, le=1.0, description="Agronomic match score (0.0 to 1.0)")
    sowing_window: str = Field(..., description="Optimal sowing/transplanting calendar window")
    spacing: str = Field(..., description="Recommended row × plant spacing")
    fertilizer_schedule: str = Field(..., description="Basal and top-dressing nutrient schedule")
    irrigation_needs: str = Field(..., description="Water requirement and recommended irrigation method")
    expected_yield: str = Field(..., description="Realistic yield potential per acre")
    estimated_net_profit: str = Field(..., description="Estimated net returns in ₹ per acre")
    rationale: str = Field(..., description="Why this crop thrives in this specific soil and season")


class BlueprintZone(BaseModel):
    """Geometric partition on the farm plot."""

    zone_id: str = Field(..., description="Unique zone identifier (e.g. plot_a, borewell_1)")
    label: str = Field(..., description="Display label (e.g. 'Plot A: Ragi', 'Compost Pit')")
    zone_type: str = Field(
        ...,
        description="Zone type: 'crop_plot', 'borewell', 'farm_pond', 'compost_pit', 'bund', 'irrigation_main', 'irrigation_sub', 'boundary_trees'",
    )
    x_m: float = Field(..., description="X offset in meters from top-left origin")
    y_m: float = Field(..., description="Y offset in meters from top-left origin")
    width_m: float = Field(..., description="Width in meters")
    length_m: float = Field(..., description="Length in meters")
    color: str = Field(..., description="Hex or SVG color fill")
    crop_name: str | None = Field(default=None, description="Assigned crop if crop_plot")
    notes: str | None = Field(default=None, description="Agronomic management note")


class FarmBlueprint(BaseModel):
    """Complete measured farm layout plan with procedural SVG rendering."""

    plot_width_m: float = Field(..., description="Total plot width in meters")
    plot_length_m: float = Field(..., description="Total plot length in meters")
    total_area_m2: float = Field(..., description="Total area in square meters")
    total_area_acres: float = Field(..., description="Total area in acres")
    shape: str = Field(default="rectangular", description="Plot geometry (rectangular, square, irregular)")
    water_source: str = Field(default="borewell", description="Water supply infrastructure")
    zones: list[BlueprintZone] = Field(default_factory=list, description="Validated layout partitions")
    svg_blueprint: str = Field(..., description="Raw SVG XML markup of the farm plan")
    svg_data_url: str = Field(..., description="Base64 data URL of the SVG for direct UI rendering & export")


class LandAnalysisResponse(BaseModel):
    """Complete response payload for Phase 4 Land Photo to Farm Plan."""

    visual_estimate: VisualSoilEstimate = Field(..., description="Vision-derived soil appraisal")
    soil_data: SoilGridsData = Field(..., description="ISRIC SoilGrids data by coordinates")
    climate: ClimateContext = Field(..., description="Open-Meteo climate & seasonal context")
    soil_remedies: list[SoilRemedy] = Field(
        default_factory=list, description="Corrective actions for weak soil"
    )
    ranked_crops: list[CropPlanRecommendation] = Field(
        default_factory=list, description="Top ranked crop options"
    )
    blueprint: FarmBlueprint = Field(..., description="Measured procedural SVG farm layout")
    decorative_illustration_url: str | None = Field(
        default=None,
        description="Optional artistic illustration of cultivated farm (FLUX.1-schnell / simulation). Clearly separated from blueprint.",
    )
    assumptions: list[str] = Field(default_factory=list, description="Explicit modeling assumptions")
    sources_cited: list[str] = Field(default_factory=list, description="Literature and database citations")
    disclaimer: str = Field(
        default="ಗಮನಿಸಿ: ಈ ಕೃಷಿ ನೀಲನಕ್ಷೆಯು (Farm Blueprint) ಗಣಿತೀಯ ಮತ್ತು ಕೃಷಿ ನಿಯಮಗಳ ಆಧಾರಿತ ಯೋಜನೆಯಾಗಿದೆ. ನಿಖರ ಕ್ಷೇತ್ರ ಅನುಷ್ಠಾನಕ್ಕೆ ಮುನ್ನ ಸ್ಥಳೀಯ ಸರ್ವೇಯರ್ ಮತ್ತು ಕೃಷಿ ಅಧಿಕಾರಿಗಳ ಮಾರ್ಗದರ್ಶನ ಪಡೆಯಿರಿ.",
        description="Mandatory disclaimer distinguishing engineering blueprint from field realities.",
    )
    language: str = Field(default="kn", description="Response language code")
