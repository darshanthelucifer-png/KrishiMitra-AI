"""
AgriSaarthi AI - ISRIC SoilGrids 2.0 Open Data Client (Phase 4).
Queries physical and chemical soil properties by GPS coordinates (0-30cm depth).
Free, zero-key REST API provided by ISRIC World Soil Information.
Includes robust timeout handling and agro-ecological zone fallbacks.
"""

import math
from typing import Optional
import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.land import SoilGridsData

logger = get_logger(__name__)

SOILGRIDS_URL = "https://rest.isric.org/soilgrids/v2.0/properties/query"


class SoilGridsService:
    """Fetches real soil physical and chemical parameters by coordinates."""

    @classmethod
    async def get_soil_properties(
        cls,
        latitude: float,
        longitude: float,
    ) -> SoilGridsData:
        """
        Queries ISRIC SoilGrids REST API for pH, clay, sand, silt, and organic carbon.
        Falls back to regional Indian agro-ecological soil baselines if network is unavailable.
        """
        params = {
            "lon": longitude,
            "lat": latitude,
            "property": ["phh2o", "clay", "sand", "silt", "soc"],
            "depth": "0-30cm",
            "value": "mean",
        }

        try:
            async with httpx.AsyncClient(timeout=3.5) as client:
                resp = await client.get(SOILGRIDS_URL, params=params)
                if resp.status_code == 200:
                    data = resp.json()
                    layers = data.get("properties", {}).get("layers", [])

                    values = {}
                    for layer in layers:
                        prop_name = layer.get("name")
                        depths = layer.get("depths", [])
                        if depths and "values" in depths[0]:
                            mean_val = depths[0]["values"].get("mean")
                            if mean_val is not None:
                                values[prop_name] = float(mean_val)

                    if "phh2o" in values and "clay" in values:
                        # SoilGrids returns phh2o scaled by 10 (e.g. 68 -> 6.8)
                        ph = round(values["phh2o"] / 10.0, 1)
                        # Clay, sand, silt are in g/kg (e.g. 240 g/kg -> 24.0%)
                        clay = round(values.get("clay", 250.0) / 10.0, 1)
                        sand = round(values.get("sand", 500.0) / 10.0, 1)
                        silt = round(values.get("silt", 250.0) / 10.0, 1)
                        # SOC is in dg/kg (e.g. 65 dg/kg -> 6.5 g/kg)
                        soc = round(values.get("soc", 60.0) / 10.0, 2)

                        logger.info(
                            f"ISRIC SoilGrids query successful ({latitude:.3f}, {longitude:.3f}): "
                            f"pH={ph}, Clay={clay}%, Sand={sand}%, Silt={silt}%, SOC={soc}g/kg"
                        )
                        return SoilGridsData(
                            source="ISRIC SoilGrids 2.0 (Open Data, Zero-Key)",
                            ph_h2o=ph,
                            clay_pct=clay,
                            sand_pct=sand,
                            silt_pct=silt,
                            organic_carbon_g_kg=soc,
                            is_live_api=True,
                        )
        except Exception as exc:
            logger.debug(f"SoilGrids API query skipped/timed out: {exc}. Using regional baseline.")

        # Regional Agro-Ecological Baseline based on Indian latitudes & longitudes
        return cls._get_regional_soil_baseline(latitude, longitude)

    @classmethod
    def _get_regional_soil_baseline(cls, latitude: float, longitude: float) -> SoilGridsData:
        """Estimates soil physics from verified Indian regional agro-ecological zones."""
        # Southern Peninsula / Deccan (Karnataka, Tamil Nadu, Andhra Pradesh)
        if 11.0 <= latitude <= 18.0 and 74.0 <= longitude <= 80.0:
            # North Karnataka black cotton zone
            if latitude > 14.5 and longitude > 75.5:
                return SoilGridsData(
                    source="Regional Baseline: Northern Karnataka Deep Black Cotton Zone",
                    ph_h2o=7.8,
                    clay_pct=42.0,
                    sand_pct=28.0,
                    silt_pct=30.0,
                    organic_carbon_g_kg=6.8,
                    is_live_api=False,
                )
            # South Karnataka red sandy loam (Ragi / Groundnut belt)
            return SoilGridsData(
                source="Regional Baseline: Southern Karnataka Red Sandy Loam Agro-Zone",
                ph_h2o=6.4,
                clay_pct=18.0,
                sand_pct=62.0,
                silt_pct=20.0,
                organic_carbon_g_kg=5.2,
                is_live_api=False,
            )

        # Indo-Gangetic Plains (Alluvial loam)
        if 23.0 <= latitude <= 30.0 and 75.0 <= longitude <= 88.0:
            return SoilGridsData(
                source="Regional Baseline: Indo-Gangetic Alluvial Plain",
                ph_h2o=7.2,
                clay_pct=22.0,
                sand_pct=45.0,
                silt_pct=33.0,
                organic_carbon_g_kg=7.5,
                is_live_api=False,
            )

        # Default Indian agricultural soil average
        return SoilGridsData(
            source="Regional Baseline: Indian Semi-Arid Agricultural Zone",
            ph_h2o=6.7,
            clay_pct=25.0,
            sand_pct=50.0,
            silt_pct=25.0,
            organic_carbon_g_kg=5.8,
            is_live_api=False,
        )
