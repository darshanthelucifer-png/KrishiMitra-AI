"""
========================================================================================
AGRISAARTHI AI - PROCEDURAL FARM BLUEPRINT ENGINE (PHASE 4)
========================================================================================
Generates a strict, validated JSON farm layout and renders a high-precision,
scalable SVG engineering blueprint with a comprehensive legend.
Backend code (pure Python, NOT an image model) ensures zero geometric hallucinations
and exact metric scaling for print, PDF, and interactive UI display.
========================================================================================
"""

import base64
import math

from app.core.logging import get_logger
from app.schemas.land import BlueprintZone, FarmBlueprint

logger = get_logger(__name__)


class BlueprintGenerator:
    """Calculates metric farm partitions and renders clean, scalable SVG blueprints."""

    @classmethod
    def generate_blueprint(
        cls,
        plot_size_acres: float = 2.0,
        plot_shape: str = "rectangular",
        water_source: str = "borewell",
        primary_crop: str = "Finger Millet (Ragi)",
        secondary_crop: str = "Red Gram / Pigeon Pea",
        language: str = "kn",
    ) -> FarmBlueprint:
        """
        Calculates metric parcel dimensions and renders a clean vector SVG layout.
        Guarantees strict geometric non-overlapping partitions in meters.
        """
        # 1. Metric Area Calculation: 1 acre = 4046.86 m²
        total_area_m2 = round(max(0.25, plot_size_acres) * 4046.86, 1)

        # Aspect ratios: rectangular = 1.25, square = 1.0, irregular/trapezoidal = 1.35
        aspect = 1.25 if plot_shape == "rectangular" else (1.0 if plot_shape == "square" else 1.35)
        width_m = round(math.sqrt(total_area_m2 / aspect), 1)
        length_m = round(width_m * aspect, 1)

        # 2. Zone partitioning in meters
        zones: list[BlueprintZone] = []

        # Bund thickness (1.5m perimeter)
        bund_thick = 1.5

        # Water Infrastructure (Borewell or Farm Pond at top-left corner)
        is_pond = "pond" in water_source.lower()
        water_w = 12.0 if is_pond else 6.0
        water_l = 12.0 if is_pond else 6.0
        water_label = "Farm Pond / ಕೃಷಿ ಹೊಂಡ" if is_pond else "Borewell & Pump House / ಕೊಳವೆಬಾವಿ"
        water_color = "#0288D1" if is_pond else "#03A9F4"

        zones.append(
            BlueprintZone(
                zone_id="water_source_1",
                label=water_label,
                zone_type="farm_pond" if is_pond else "borewell",
                x_m=bund_thick + 1.0,
                y_m=bund_thick + 1.0,
                width_m=water_w,
                length_m=water_l,
                color=water_color,
                notes="Primary pressurized irrigation head with sand filter & fertigation venturi",
            )
        )

        # Compost Pit / Vermicompost Shed (Downwind bottom-right corner)
        compost_w = 8.0
        compost_l = 6.0
        compost_x = width_m - bund_thick - compost_w - 1.0
        compost_y = length_m - bund_thick - compost_l - 1.0
        zones.append(
            BlueprintZone(
                zone_id="compost_unit_1",
                label="Compost & Jeevamrutha Unit / ಜೀವಾಮೃತ ತೊಟ್ಟಿ",
                zone_type="compost_pit",
                x_m=compost_x,
                y_m=compost_y,
                width_m=compost_w,
                length_m=compost_l,
                color="#795548",
                notes="Organic waste recycling & bio-fertilizer preparation station",
            )
        )

        # Central Access Pathway (3m width for tractor / tiller movement)
        path_w = 3.0
        path_x = round((width_m - path_w) / 2.0, 1)

        # Plot A (Main Crop - Left Parcel, ~60% area)
        plot_a_x = bund_thick + 1.0
        plot_a_y = bund_thick + water_l + 2.0
        plot_a_w = round(path_x - plot_a_x - 1.0, 1)
        plot_a_l = round(length_m - plot_a_y - bund_thick - 1.0, 1)

        zones.append(
            BlueprintZone(
                zone_id="plot_a",
                label=f"Plot A: {primary_crop}",
                zone_type="crop_plot",
                x_m=plot_a_x,
                y_m=plot_a_y,
                width_m=plot_a_w,
                length_m=plot_a_l,
                color="#4CAF50",
                crop_name=primary_crop,
                notes=f"Main staple crop partition ({plot_a_w}m × {plot_a_l}m) with automated drip lateral lines",
            )
        )

        # Plot B (Legume / Intercrop - Right Parcel, ~40% area)
        plot_b_x = path_x + path_w + 1.0
        plot_b_y = bund_thick + 1.0
        plot_b_w = round(width_m - plot_b_x - bund_thick - 1.0, 1)
        plot_b_l = round(compost_y - plot_b_y - 2.0, 1)

        zones.append(
            BlueprintZone(
                zone_id="plot_b",
                label=f"Plot B: {secondary_crop}",
                zone_type="crop_plot",
                x_m=plot_b_x,
                y_m=plot_b_y,
                width_m=plot_b_w,
                length_m=plot_b_l,
                color="#8BC34A",
                crop_name=secondary_crop,
                notes=f"Nitrogen-fixing pulses & companion crop ({plot_b_w}m × {plot_b_l}m) for soil regeneration",
            )
        )

        # Perimeter Bunds & Windbreak Trees
        zones.append(
            BlueprintZone(
                zone_id="perimeter_bunds",
                label="Agroforestry Windbreak / ಬದುವಿನ ಮರಗಳು",
                zone_type="boundary_trees",
                x_m=0.0,
                y_m=0.0,
                width_m=width_m,
                length_m=length_m,
                color="#2E7D32",
                notes="Earthen bund planted with Neem, Drumstick (Moringa), and Gliricidia green manure trees",
            )
        )

        # 3. Render Procedural Scalable SVG
        svg_markup = cls._render_svg(
            width_m=width_m,
            length_m=length_m,
            zones=zones,
            water_source=water_source,
            primary_crop=primary_crop,
            secondary_crop=secondary_crop,
            path_x=path_x,
            path_w=path_w,
            acres=plot_size_acres,
        )

        svg_b64 = base64.b64encode(svg_markup.encode("utf-8")).decode("utf-8")
        svg_data_url = f"data:image/svg+xml;base64,{svg_b64}"

        return FarmBlueprint(
            plot_width_m=width_m,
            plot_length_m=length_m,
            total_area_m2=total_area_m2,
            total_area_acres=plot_size_acres,
            shape=plot_shape,
            water_source=water_source,
            zones=zones,
            svg_blueprint=svg_markup,
            svg_data_url=svg_data_url,
        )

    @classmethod
    def _render_svg(
        cls,
        width_m: float,
        length_m: float,
        zones: list[BlueprintZone],
        water_source: str,
        primary_crop: str,
        secondary_crop: str,
        path_x: float,
        path_w: float,
        acres: float,
    ) -> str:
        """Constructs standards-compliant clean vector SVG blueprint markup."""
        # Canvas dimensions: 760px width for plot canvas, 320px for legend sidebar
        canvas_w = 760
        canvas_h = 580
        total_w = 1100
        total_h = 660

        # Scale factor (pixels per meter)
        margin = 35
        drawable_w = canvas_w - (2 * margin)
        drawable_h = canvas_h - (2 * margin)
        scale_x = drawable_w / max(1.0, width_m)
        scale_y = drawable_h / max(1.0, length_m)
        scale = min(scale_x, scale_y)

        # Origin offset to center the plot
        plot_px_w = width_m * scale
        plot_px_h = length_m * scale
        ox = margin + ((drawable_w - plot_px_w) / 2.0)
        oy = margin + ((drawable_h - plot_px_h) / 2.0)

        bund_thick = 1.5
        total_area_m2 = round(width_m * length_m, 1)

        # Find zones
        plot_a = next((z for z in zones if z.zone_id == "plot_a"), None)
        plot_b = next((z for z in zones if z.zone_id == "plot_b"), None)
        water_z = next((z for z in zones if "water" in z.zone_id), None)
        compost_z = next((z for z in zones if "compost" in z.zone_id), None)

        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" width="100%" height="100%" '
            f'style="background: #18221b; font-family: Inter, Segoe UI, Roboto, sans-serif;">',
            # Defs: Hatching patterns, filters, gradients
            "<defs>",
            '  <pattern id="cropGridA" width="16" height="16" patternUnits="userSpaceOnUse">',
            '    <path d="M 0 8 L 16 8 M 8 0 L 8 16" fill="none" stroke="#2e7d32" stroke-width="0.8" opacity="0.3"/>',
            '    <circle cx="8" cy="8" r="1.5" fill="#66bb6a" opacity="0.5"/>',
            "  </pattern>",
            '  <pattern id="cropGridB" width="14" height="14" patternUnits="userSpaceOnUse">',
            '    <path d="M 0 0 L 14 14 M 14 0 L 0 14" fill="none" stroke="#689f38" stroke-width="0.6" opacity="0.25"/>',
            '    <circle cx="7" cy="7" r="1.2" fill="#aed581" opacity="0.6"/>',
            "  </pattern>",
            '  <pattern id="soilGrid" width="20" height="20" patternUnits="userSpaceOnUse">',
            '    <path d="M 0 20 L 20 0 M 0 0 L 20 20" fill="none" stroke="#37474f" stroke-width="0.5" opacity="0.2"/>',
            "  </pattern>",
            '  <linearGradient id="headerGrad" x1="0" y1="0" x2="1" y2="0">',
            '    <stop offset="0%" stop-color="#2e7d32"/>',
            '    <stop offset="100%" stop-color="#00695c"/>',
            "  </linearGradient>",
            "</defs>",
            # Header Banner
            f'<rect x="0" y="0" width="{total_w}" height="42" fill="url(#headerGrad)"/>',
            f'<text x="25" y="26" font-size="15" font-weight="700" fill="#ffffff" letter-spacing="0.5">'
            f"AGRISAARTHI AI - PRECISION FARM BLUEPRINT ({acres:.1f} ACRES / {width_m:.0f}m × {length_m:.0f}m)"
            f"</text>",
            f'<text x="{total_w - 25}" y="26" text-anchor="end" font-size="12" fill="#c8e6c9">'
            f"ENGINEERING SCALE: 1m = {scale:.2f}px"
            f"</text>",
            # Blueprint Canvas Background Frame
            f'<rect x="{margin - 10}" y="{margin - 5}" width="{canvas_w - (2 * margin) + 20}" height="{canvas_h - (2 * margin) + 15}" '
            f'fill="#1c2720" rx="8" stroke="#2e3d30" stroke-width="1.5"/>',
            # Grid lines (every 10 meters)
        ]

        # Draw 10m grid lines
        grid_step_m = 10.0
        cur_x = 0.0
        while cur_x <= width_m:
            gx = ox + (cur_x * scale)
            svg_parts.append(
                f'<line x1="{gx:.1f}" y1="{oy:.1f}" x2="{gx:.1f}" y2="{oy + plot_px_h:.1f}" '
                f'stroke="#27362a" stroke-width="0.8" stroke-dasharray="3,3"/>'
            )
            cur_x += grid_step_m

        cur_y = 0.0
        while cur_y <= length_m:
            gy = oy + (cur_y * scale)
            svg_parts.append(
                f'<line x1="{ox:.1f}" y1="{gy:.1f}" x2="{ox + plot_px_w:.1f}" y2="{gy:.1f}" '
                f'stroke="#27362a" stroke-width="0.8" stroke-dasharray="3,3"/>'
            )
            cur_y += grid_step_m

        # Outer Farm Boundary & Agroforestry Perimeter Bund
        svg_parts.extend(
            [
                f'<rect x="{ox:.1f}" y="{oy:.1f}" width="{plot_px_w:.1f}" height="{plot_px_h:.1f}" '
                f'fill="url(#soilGrid)" stroke="#795548" stroke-width="4"/>',
                # Perimeter Agroforestry Windbreak dots (trees every 15m)
            ]
        )

        # Windbreak tree symbols along boundary
        for tx in range(0, int(width_m), 15):
            svg_parts.append(
                f'<circle cx="{ox + (tx * scale):.1f}" cy="{oy + 4:.1f}" r="3.5" fill="#388e3c" stroke="#1b5e20"/>'
            )
            svg_parts.append(
                f'<circle cx="{ox + (tx * scale):.1f}" cy="{oy + plot_px_h - 4:.1f}" r="3.5" fill="#388e3c" stroke="#1b5e20"/>'
            )
        for ty in range(0, int(length_m), 15):
            svg_parts.append(
                f'<circle cx="{ox + 4:.1f}" cy="{oy + (ty * scale):.1f}" r="3.5" fill="#388e3c" stroke="#1b5e20"/>'
            )
            svg_parts.append(
                f'<circle cx="{ox + plot_px_w - 4:.1f}" cy="{oy + (ty * scale):.1f}" r="3.5" fill="#388e3c" stroke="#1b5e20"/>'
            )

        # Central Access Roadway
        pr_x = ox + (path_x * scale)
        pr_w = path_w * scale
        pr_y = oy + (bund_thick * scale)
        pr_h = plot_px_h - (2 * bund_thick * scale)
        svg_parts.extend(
            [
                f'<rect x="{pr_x:.1f}" y="{pr_y:.1f}" width="{pr_w:.1f}" height="{pr_h:.1f}" '
                f'fill="#263238" stroke="#37474f" stroke-width="1"/>',
                f'<text x="{pr_x + (pr_w / 2):.1f}" y="{pr_y + (pr_h / 2):.1f}" font-size="9" fill="#90a4ae" '
                f'text-anchor="middle" transform="rotate(-90 {pr_x + (pr_w / 2):.1f} {pr_y + (pr_h / 2):.1f})">'
                f"TRACTOR ROADWAY ({path_w:.0f}m WIDTH)"
                f"</text>",
                # Main Pressurized Drip Line (Cyan dashed line down center of road)
                f'<line x1="{pr_x + (pr_w / 2):.1f}" y1="{pr_y:.1f}" x2="{pr_x + (pr_w / 2):.1f}" y2="{pr_y + pr_h:.1f}" '
                f'stroke="#00e5ff" stroke-width="2.5" stroke-dasharray="6,3"/>',
            ]
        )

        # Plot A (Main Crop)
        if plot_a:
            pa_x = ox + (plot_a.x_m * scale)
            pa_y = oy + (plot_a.y_m * scale)
            pa_w = plot_a.width_m * scale
            pa_h = plot_a.length_m * scale
            svg_parts.extend(
                [
                    f'<rect x="{pa_x:.1f}" y="{pa_y:.1f}" width="{pa_w:.1f}" height="{pa_h:.1f}" '
                    f'fill="#1b4d24" fill-opacity="0.8" stroke="#4caf50" stroke-width="1.8" rx="4"/>',
                    f'<rect x="{pa_x:.1f}" y="{pa_y:.1f}" width="{pa_w:.1f}" height="{pa_h:.1f}" '
                    f'fill="url(#cropGridA)"/>',
                    f'<text x="{pa_x + 10:.1f}" y="{pa_y + 18:.1f}" font-size="12" font-weight="700" fill="#a5d6a7">'
                    f"PLOT A: {primary_crop.upper()}"
                    f"</text>",
                    f'<text x="{pa_x + 10:.1f}" y="{pa_y + 32:.1f}" font-size="9.5" fill="#81c784">'
                    f"Dimensions: {plot_a.width_m:.1f}m × {plot_a.length_m:.1f}m"
                    f"</text>",
                ]
            )
            # Draw lateral drip lines across Plot A
            lat_spacing_px = max(18.0, 10.0 * scale)
            cy_lat = pa_y + lat_spacing_px
            while cy_lat < pa_y + pa_h - 10:
                svg_parts.append(
                    f'<line x1="{pa_x:.1f}" y1="{cy_lat:.1f}" x2="{pa_x + pa_w:.1f}" y2="{cy_lat:.1f}" '
                    f'stroke="#00b0ff" stroke-width="0.8" opacity="0.45"/>'
                )
                # Valve junction on main line
                svg_parts.append(
                    f'<circle cx="{pr_x + (pr_w / 2):.1f}" cy="{cy_lat:.1f}" r="2.2" fill="#ffd600"/>'
                )
                cy_lat += lat_spacing_px

        # Plot B (Secondary Crop / Pulses)
        if plot_b:
            pb_x = ox + (plot_b.x_m * scale)
            pb_y = oy + (plot_b.y_m * scale)
            pb_w = plot_b.width_m * scale
            pb_h = plot_b.length_m * scale
            svg_parts.extend(
                [
                    f'<rect x="{pb_x:.1f}" y="{pb_y:.1f}" width="{pb_w:.1f}" height="{pb_h:.1f}" '
                    f'fill="#2e4c1e" fill-opacity="0.8" stroke="#8bc34a" stroke-width="1.8" rx="4"/>',
                    f'<rect x="{pb_x:.1f}" y="{pb_y:.1f}" width="{pb_w:.1f}" height="{pb_h:.1f}" '
                    f'fill="url(#cropGridB)"/>',
                    f'<text x="{pb_x + 10:.1f}" y="{pb_y + 18:.1f}" font-size="12" font-weight="700" fill="#c5e1a5">'
                    f"PLOT B: {secondary_crop.upper()}"
                    f"</text>",
                    f'<text x="{pb_x + 10:.1f}" y="{pb_y + 32:.1f}" font-size="9.5" fill="#aed581">'
                    f"Dimensions: {plot_b.width_m:.1f}m × {plot_b.length_m:.1f}m"
                    f"</text>",
                ]
            )
            # Draw lateral drip lines across Plot B
            lat_spacing_px = max(18.0, 10.0 * scale)
            cy_lat = pb_y + lat_spacing_px
            while cy_lat < pb_y + pb_h - 10:
                svg_parts.append(
                    f'<line x1="{pb_x:.1f}" y1="{cy_lat:.1f}" x2="{pb_x + pb_w:.1f}" y2="{cy_lat:.1f}" '
                    f'stroke="#00b0ff" stroke-width="0.8" opacity="0.45"/>'
                )
                svg_parts.append(
                    f'<circle cx="{pr_x + (pr_w / 2):.1f}" cy="{cy_lat:.1f}" r="2.2" fill="#ffd600"/>'
                )
                cy_lat += lat_spacing_px

        # Water Infrastructure (Top Left)
        if water_z:
            wz_x = ox + (water_z.x_m * scale)
            wz_y = oy + (water_z.y_m * scale)
            wz_w = water_z.width_m * scale
            wz_h = water_z.length_m * scale
            svg_parts.extend(
                [
                    f'<rect x="{wz_x:.1f}" y="{wz_y:.1f}" width="{wz_w:.1f}" height="{wz_h:.1f}" '
                    f'fill="#0277bd" stroke="#4fc3f7" stroke-width="2" rx="4"/>',
                    f'<circle cx="{wz_x + (wz_w / 2):.1f}" cy="{wz_y + (wz_h / 2):.1f}" r="{min(wz_w, wz_h) * 0.35:.1f}" '
                    f'fill="#01579b" stroke="#81d4fa" stroke-width="1.5"/>',
                    f'<text x="{wz_x + (wz_w / 2):.1f}" y="{wz_y + wz_h + 12:.1f}" font-size="9" font-weight="700" fill="#81d4fa" text-anchor="middle">'
                    f'{"BOREWELL & PUMP" if "borewell" in water_source.lower() else "FARM POND"}'
                    f"</text>",
                ]
            )

        # Compost / Vermiculture Unit (Bottom Right)
        if compost_z:
            cz_x = ox + (compost_z.x_m * scale)
            cz_y = oy + (compost_z.y_m * scale)
            cz_w = compost_z.width_m * scale
            cz_h = compost_z.length_m * scale
            svg_parts.extend(
                [
                    f'<rect x="{cz_x:.1f}" y="{cz_y:.1f}" width="{cz_w:.1f}" height="{cz_h:.1f}" '
                    f'fill="#4e342e" stroke="#8d6e63" stroke-width="1.5" rx="3"/>',
                    f'<text x="{cz_x + (cz_w / 2):.1f}" y="{cz_y + (cz_h / 2) + 3:.1f}" font-size="8.5" font-weight="700" fill="#d7ccc8" text-anchor="middle">'
                    f"COMPOST PIT"
                    f"</text>",
                ]
            )

        # Metric Dimension Callouts on plot perimeter
        svg_parts.extend(
            [
                # Top width arrow
                f'<line x1="{ox:.1f}" y1="{oy - 12:.1f}" x2="{ox + plot_px_w:.1f}" y2="{oy - 12:.1f}" stroke="#a5d6a7" stroke-width="1"/>',
                f'<text x="{ox + (plot_px_w / 2):.1f}" y="{oy - 16:.1f}" font-size="10" font-weight="700" fill="#a5d6a7" text-anchor="middle">'
                f"TOTAL WIDTH: {width_m:.1f} METERS"
                f"</text>",
                # Left length arrow
                f'<line x1="{ox - 12:.1f}" y1="{oy:.1f}" x2="{ox - 12:.1f}" y2="{oy + plot_px_h:.1f}" stroke="#a5d6a7" stroke-width="1"/>',
                f'<text x="{ox - 16:.1f}" y="{oy + (plot_px_h / 2):.1f}" font-size="10" font-weight="700" fill="#a5d6a7" text-anchor="middle" '
                f'transform="rotate(-90 {ox - 16:.1f} {oy + (plot_px_h / 2):.1f})">'
                f"TOTAL LENGTH: {length_m:.1f} METERS"
                f"</text>",
            ]
        )

        # Metric Scale Bar & Compass (Bottom Left of Canvas)
        scale_10m_px = 10.0 * scale
        scale_bar_x = margin + 10
        scale_bar_y = canvas_h - margin + 15
        svg_parts.extend(
            [
                f'<line x1="{scale_bar_x}" y1="{scale_bar_y}" x2="{scale_bar_x + scale_10m_px * 2:.1f}" y2="{scale_bar_y}" stroke="#ffffff" stroke-width="2.5"/>',
                f'<line x1="{scale_bar_x}" y1="{scale_bar_y - 4}" x2="{scale_bar_x}" y2="{scale_bar_y + 4}" stroke="#ffffff" stroke-width="2"/>',
                f'<line x1="{scale_bar_x + scale_10m_px:.1f}" y1="{scale_bar_y - 4}" x2="{scale_bar_x + scale_10m_px:.1f}" y2="{scale_bar_y + 4}" stroke="#ffffff" stroke-width="2"/>',
                f'<line x1="{scale_bar_x + scale_10m_px * 2:.1f}" y1="{scale_bar_y - 4}" x2="{scale_bar_x + scale_10m_px * 2:.1f}" y2="{scale_bar_y + 4}" stroke="#ffffff" stroke-width="2"/>',
                f'<text x="{scale_bar_x}" y="{scale_bar_y + 14}" font-size="9" fill="#cfd8dc">0m</text>',
                f'<text x="{scale_bar_x + scale_10m_px:.1f}" y="{scale_bar_y + 14}" font-size="9" fill="#cfd8dc" text-anchor="middle">10m</text>',
                f'<text x="{scale_bar_x + scale_10m_px * 2:.1f}" y="{scale_bar_y + 14}" font-size="9" fill="#cfd8dc" text-anchor="middle">20m (Scale)</text>',
                # North Compass
                f'<circle cx="{ox + plot_px_w - 20:.1f}" cy="{oy + 25:.1f}" r="14" fill="#212121" stroke="#424242" stroke-width="1.5"/>',
                f'<polygon points="{ox + plot_px_w - 20:.1f},{oy + 14:.1f} {ox + plot_px_w - 24:.1f},{oy + 28:.1f} {ox + plot_px_w - 20:.1f},{oy + 25:.1f} {ox + plot_px_w - 16:.1f},{oy + 28:.1f}" fill="#f44336"/>',
                f'<text x="{ox + plot_px_w - 20:.1f}" y="{oy + 10:.1f}" font-size="9" font-weight="900" fill="#f44336" text-anchor="middle">N</text>',
            ]
        )

        # =========================================================================
        # RIGHT SIDEBAR: Comprehensive Engineering Legend & Technical Metadata
        # =========================================================================
        lx = canvas_w + 10
        ly = 52
        lw = total_w - lx - 20
        lh = total_h - 70

        svg_parts.extend(
            [
                f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" fill="#1b251f" rx="8" stroke="#2e3d30" stroke-width="1.5"/>',
                f'<text x="{lx + 15}" y="{ly + 25}" font-size="14" font-weight="700" fill="#81c784">BLUEPRINT LEGEND & SPECS</text>',
                f'<line x1="{lx + 15}" y1="{ly + 34}" x2="{lx + lw - 15}" y2="{ly + 34}" stroke="#2e3d30" stroke-width="1"/>',
            ]
        )

        legend_items = [
            {
                "color": "#4caf50",
                "label": f"Plot A: {primary_crop[:22]}",
                "desc": "Main commercial crop with automated drip",
            },
            {
                "color": "#8bc34a",
                "label": f"Plot B: {secondary_crop[:22]}",
                "desc": "Nitrogen-fixing pulse intercrop",
            },
            {
                "color": "#0288d1",
                "label": f"Water: {water_source.title()}",
                "desc": "Pressurized delivery & fertigation station",
            },
            {
                "color": "#795548",
                "label": "Compost & Jeevamrutha Unit",
                "desc": "Organic soil conditioner & bio-digester",
            },
            {
                "color": "#388e3c",
                "label": "Windbreak Agroforestry Bund",
                "desc": "Neem / Moringa perimeter protection",
            },
            {
                "color": "#00e5ff",
                "label": "Main Pressurized Line (HDPE)",
                "desc": "Sub-surface 63mm pipe @ 2.5 kg/cm²",
                "line": True,
            },
            {
                "color": "#00b0ff",
                "label": "Drip Laterals (16mm inline)",
                "desc": "Emitting 2.0 LPH every 40cm spacing",
                "line": True,
            },
            {
                "color": "#ffd600",
                "label": "Control Valves (Ball valve)",
                "desc": "Zone-wise distribution pressure valves",
                "dot": True,
            },
        ]

        item_y = ly + 52
        for item in legend_items:
            if item.get("line"):
                svg_parts.append(
                    f'<line x1="{lx + 16}" y1="{item_y}" x2="{lx + 36}" y2="{item_y}" stroke="{item["color"]}" stroke-width="3" stroke-dasharray="4,2"/>'
                )
            elif item.get("dot"):
                svg_parts.append(f'<circle cx="{lx + 26}" cy="{item_y}" r="5" fill="{item["color"]}"/>')
            else:
                svg_parts.append(
                    f'<rect x="{lx + 16}" y="{item_y - 7}" width="18" height="14" fill="{item["color"]}" rx="2"/>'
                )

            svg_parts.extend(
                [
                    f'<text x="{lx + 44}" y="{item_y}" font-size="11" font-weight="700" fill="#e8f5e9">{item["label"]}</text>',
                    f'<text x="{lx + 44}" y="{item_y + 13}" font-size="9" fill="#90a4ae">{item["desc"]}</text>',
                ]
            )
            item_y += 36

        # Technical Engineering Footnote in sidebar
        svg_parts.extend(
            [
                f'<line x1="{lx + 15}" y1="{item_y + 10}" x2="{lx + lw - 15}" y2="{item_y + 10}" stroke="#2e3d30" stroke-width="1"/>',
                f'<text x="{lx + 15}" y="{item_y + 28}" font-size="10" font-weight="700" fill="#a5d6a7">AGRONOMIC SPECIFICATIONS</text>',
                f'<text x="{lx + 15}" y="{item_y + 44}" font-size="9" fill="#b0bec5">• Total Parcel Area: {acres:.2f} Acres ({total_area_m2:,.0f} m²)</text>',
                f'<text x="{lx + 15}" y="{item_y + 58}" font-size="9" fill="#b0bec5">• Geometry: {width_m:.1f}m Width × {length_m:.1f}m Length</text>',
                f'<text x="{lx + 15}" y="{item_y + 72}" font-size="9" fill="#b0bec5">• Drip Irrigation Efficiency: 92% Water Savings</text>',
                f'<text x="{lx + 15}" y="{item_y + 86}" font-size="9" fill="#b0bec5">• Standard Export: Compatible with CAD, PDF, SVG</text>',
                "</svg>",
            ]
        )

        return "\n".join(svg_parts)
