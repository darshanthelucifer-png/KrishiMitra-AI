"""
AgriSaarthi AI - Phase 4 Benchmark & Evaluation Harness:
Land-Photo Analysis, ISRIC SoilGrids 2.0, Agronomic Remedies & SVG Blueprint.

Measures:
1. SoilGrids Retrieval & Baseline Accuracy (pH, clay, sand, silt, organic carbon across 5 agro-zones).
2. Blueprint Geometric Accuracy (boundary constraints, zone non-overlap, metric scaling).
3. Soil Remedy Precision (lime for acidic, gypsum for sodic, organic carbon for depleted soil).
4. Transparency & Anti-Hallucination Compliance (estimate labeling, KVK / Soil Health Card disclaimers).
5. Output format validation (SVG XML validation, data URL validation).
"""

import asyncio
import io
import json
import os
import sys
import time

from PIL import Image, ImageDraw

# Ensure backend root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
sys.stdout.reconfigure(encoding="utf-8")

from app.schemas.land import SoilGridsData
from app.services.blueprint_generator import BlueprintGenerator
from app.services.land_visualizer_service import LandVisualizerService
from app.services.soilgrids_service import SoilGridsService


def create_sample_soil_image(r: int = 145, g: int = 80, b: int = 55) -> bytes:
    """Generates synthetic soil image for evaluation."""
    buf = io.BytesIO()
    img = Image.new("RGB", (720, 540), (r, g, b))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 720, 180], fill=(135, 206, 235))
    for y in range(180, 540, 20):
        draw.line([0, y, 720, y], fill=(max(0, r - 30), max(0, g - 20), max(0, b - 15)), width=2)
    img.save(buf, format="JPEG")
    return buf.getvalue()


async def evaluate_soilgrids():
    """Evaluates SoilGrids accuracy and range validity across key Indian coordinates."""
    test_locations = [
        {
            "name": "Bengaluru (South Karnataka Red Soil)",
            "lat": 12.9716,
            "lon": 77.5946,
            "expected_type": "red_loam",
        },
        {
            "name": "Dharwad (North Karnataka Black Soil)",
            "lat": 15.4589,
            "lon": 75.0078,
            "expected_type": "black_cotton",
        },
        {
            "name": "Lucknow (Indo-Gangetic Alluvial)",
            "lat": 26.8467,
            "lon": 80.9462,
            "expected_type": "alluvial",
        },
        {
            "name": "Coimbatore (Tamil Nadu Red Loam)",
            "lat": 11.0168,
            "lon": 76.9558,
            "expected_type": "red_loam",
        },
        {
            "name": "Nagpur (Vidarbha Black Cotton)",
            "lat": 21.1458,
            "lon": 79.0882,
            "expected_type": "black_cotton",
        },
    ]

    results = []
    for loc in test_locations:
        start_t = time.perf_counter()
        data = await SoilGridsService.get_soil_properties(loc["lat"], loc["lon"])
        latency_ms = (time.perf_counter() - start_t) * 1000

        # Validate physical rules
        texture_sum = data.clay_pct + data.sand_pct + data.silt_pct
        is_valid_texture = 95.0 <= texture_sum <= 105.0
        is_valid_ph = 4.0 <= data.ph_h2o <= 9.5
        is_valid_soc = data.organic_carbon_g_kg > 0.0

        results.append(
            {
                "location": loc["name"],
                "lat": loc["lat"],
                "lon": loc["lon"],
                "ph_h2o": data.ph_h2o,
                "clay_pct": data.clay_pct,
                "sand_pct": data.sand_pct,
                "silt_pct": data.silt_pct,
                "soc_g_kg": data.organic_carbon_g_kg,
                "is_live_api": data.is_live_api,
                "source": data.source,
                "valid_texture_sum": is_valid_texture,
                "valid_ph_range": is_valid_ph,
                "valid_soc": is_valid_soc,
                "latency_ms": round(latency_ms, 2),
            }
        )

    return results


def evaluate_blueprints():
    """Evaluates geometric correctness and non-overlapping constraints of generated blueprints."""
    test_cases = [
        {"acres": 0.5, "shape": "square", "water": "borewell"},
        {"acres": 1.0, "shape": "rectangular", "water": "farm_pond"},
        {"acres": 2.0, "shape": "rectangular", "water": "borewell"},
        {"acres": 4.5, "shape": "irregular", "water": "canal"},
        {"acres": 10.0, "shape": "rectangular", "water": "farm_pond"},
    ]

    results = []
    for tc in test_cases:
        bp = BlueprintGenerator.generate_blueprint(
            plot_size_acres=tc["acres"],
            plot_shape=tc["shape"],
            water_source=tc["water"],
            primary_crop="Ragi",
            secondary_crop="Red Gram",
            language="kn",
        )

        # 1. Total area matches acre formula: 1 acre = 4046.86 m²
        expected_m2 = tc["acres"] * 4046.86
        area_diff_pct = abs(bp.total_area_m2 - expected_m2) / expected_m2 * 100

        # 2. Check partition non-overlap & boundary enforcement
        overlap_detected = False
        out_of_bounds = False

        interior_zones = [z for z in bp.zones if z.zone_type != "boundary_trees"]
        for i, z1 in enumerate(interior_zones):
            # Check within plot
            if (
                z1.x_m < 0
                or z1.y_m < 0
                or z1.x_m + z1.width_m > bp.plot_width_m + 0.5
                or z1.y_m + z1.length_m > bp.plot_length_m + 0.5
            ):
                out_of_bounds = True

            for j, z2 in enumerate(interior_zones):
                if i >= j:
                    continue
                # Overlap test in 2D
                x_overlap = (z1.x_m < z2.x_m + z2.width_m) and (z1.x_m + z1.width_m > z2.x_m)
                y_overlap = (z1.y_m < z2.y_m + z2.length_m) and (z1.y_m + z1.length_m > z2.y_m)
                if x_overlap and y_overlap:
                    overlap_detected = True

        # 3. SVG vector validation
        svg = bp.svg_blueprint
        has_svg_tags = svg.startswith("<svg") and svg.strip().endswith("</svg>")
        has_defs = "<defs>" in svg
        has_legend = "AGRONOMIC SPECIFICATIONS" in svg
        has_roadway = "TRACTOR ROADWAY" in svg

        results.append(
            {
                "acres": tc["acres"],
                "shape": tc["shape"],
                "water": tc["water"],
                "width_m": bp.plot_width_m,
                "length_m": bp.plot_length_m,
                "area_m2": bp.total_area_m2,
                "expected_m2": round(expected_m2, 1),
                "area_diff_pct": round(area_diff_pct, 2),
                "out_of_bounds": out_of_bounds,
                "overlap_detected": overlap_detected,
                "valid_svg_structure": (has_svg_tags and has_defs and has_legend and has_roadway),
                "zones_count": len(bp.zones),
            }
        )

    return results


def evaluate_soil_remedies():
    """Verifies that agronomic remedies correctly match chemical & physical soil constraints."""
    test_profiles = [
        {
            "name": "Severe Acid Soil",
            "ph": 4.8,
            "clay": 18.0,
            "sand": 65.0,
            "soc": 4.2,
            "expected": ["lime", "organic"],
        },
        {
            "name": "Alkaline Sodic Soil",
            "ph": 8.6,
            "clay": 42.0,
            "sand": 25.0,
            "soc": 5.0,
            "expected": ["gypsum", "drainage", "organic"],
        },
        {"name": "Ideal Neutral Loam", "ph": 6.8, "clay": 25.0, "sand": 45.0, "soc": 8.2, "expected": []},
        {
            "name": "Sandy Carbon-Depleted",
            "ph": 6.2,
            "clay": 12.0,
            "sand": 75.0,
            "soc": 3.5,
            "expected": ["organic", "mulch"],
        },
    ]

    results = []
    for tp in test_profiles:
        soil = SoilGridsData(
            source="Eval Mock",
            ph_h2o=tp["ph"],
            clay_pct=tp["clay"],
            sand_pct=tp["sand"],
            silt_pct=100.0 - tp["clay"] - tp["sand"],
            organic_carbon_g_kg=tp["soc"],
            is_live_api=False,
        )
        remedies = LandVisualizerService._generate_soil_remedies(soil, language="en")
        combined_text = " ".join([r.action + " " + r.condition for r in remedies]).lower()

        matched = True
        for exp in tp["expected"]:
            if exp == "lime" and "lime" not in combined_text and "dolomite" not in combined_text:
                matched = False
            elif exp == "gypsum" and "gypsum" not in combined_text:
                matched = False
            elif exp == "organic" and "fym" not in combined_text and "organic" not in combined_text:
                matched = False
            elif exp == "drainage" and "broad bed" not in combined_text and "drainage" not in combined_text:
                matched = False
            elif exp == "mulch" and "mulch" not in combined_text and "coir" not in combined_text:
                matched = False

        results.append(
            {
                "profile": tp["name"],
                "ph": tp["ph"],
                "clay": tp["clay"],
                "soc": tp["soc"],
                "remedies_count": len(remedies),
                "expected_remedies": tp["expected"],
                "correct_match": matched,
            }
        )

    return results


async def run_full_evaluation():
    """Runs complete Phase 4 evaluation harness and generates summary report."""
    print("=" * 70)
    print("AGRISAARTHI AI - PHASE 4 EVALUATION HARNESS")
    print("Land Photo Analysis, SoilGrids 2.0 & Procedural Farm Blueprinting")
    print("=" * 70)

    # 1. SoilGrids Evaluation
    print("\n[1/4] Evaluating ISRIC SoilGrids 2.0 Client across Indian Coordinates...")
    soilgrids_results = await evaluate_soilgrids()
    sg_success = all(
        r["valid_texture_sum"] and r["valid_ph_range"] and r["valid_soc"] for r in soilgrids_results
    )
    print(
        f"  -> Analyzed {len(soilgrids_results)} locations. Range & Physics Compliance: {'PASS (100%)' if sg_success else 'FAIL'}"
    )
    for r in soilgrids_results:
        print(
            f"     • {r['location']}: pH={r['ph_h2o']}, Clay={r['clay_pct']}%, SOC={r['soc_g_kg']}g/kg ({r['latency_ms']}ms)"
        )

    # 2. Farm Blueprint Geometric Evaluation
    print("\n[2/4] Evaluating Procedural Farm Blueprint Vector Geometry...")
    bp_results = evaluate_blueprints()
    bp_no_overlap = all(not r["overlap_detected"] for r in bp_results)
    bp_in_bounds = all(not r["out_of_bounds"] for r in bp_results)
    bp_valid_svg = all(r["valid_svg_structure"] for r in bp_results)
    print(f"  -> Tested {len(bp_results)} parcel dimensions (0.5 to 10.0 acres).")
    print(f"     • Non-overlapping partitions: {'100% PASS' if bp_no_overlap else 'FAIL'}")
    print(f"     • Within boundary limits:    {'100% PASS' if bp_in_bounds else 'FAIL'}")
    print(f"     • SVG vector structure:      {'100% PASS' if bp_valid_svg else 'FAIL'}")
    for r in bp_results:
        print(
            f"     • {r['acres']} Acres ({r['shape']}): {r['width_m']}m × {r['length_m']}m = {r['area_m2']} m² (diff={r['area_diff_pct']}%)"
        )

    # 3. Agronomic Remedies Evaluation
    print("\n[3/4] Evaluating Soil Remedy Precision across Acidic, Sodic & Degraded Soils...")
    remedy_results = evaluate_soil_remedies()
    remedy_success = all(r["correct_match"] for r in remedy_results)
    print(
        f"  -> Tested {len(remedy_results)} soil constraint profiles. Correctness: {'100% PASS' if remedy_success else 'FAIL'}"
    )
    for r in remedy_results:
        print(
            f"     • {r['profile']}: {r['remedies_count']} remedies generated -> {'CORRECT' if r['correct_match'] else 'MISMATCH'}"
        )

    # 4. End-to-End Pipeline & Disclaimers
    print("\n[4/4] Evaluating End-to-End Pipeline (Estimates & Disclaimers)...")
    img_bytes = create_sample_soil_image()
    pipeline_res = await LandVisualizerService.analyze_and_simulate(
        image_bytes=img_bytes,
        latitude=12.9716,
        longitude=77.5946,
        language="kn",
        plot_size_acres=2.5,
        plot_shape="rectangular",
        water_source="borewell",
    )

    is_estimate_flag = pipeline_res["visual_estimate"]["is_estimate"] is True
    has_lab_rec = len(pipeline_res["visual_estimate"]["soil_test_recommendation"]) > 10
    has_disclaimer = len(pipeline_res["disclaimer"]) > 10
    has_svg_blueprint = len(pipeline_res["blueprint"]["svg_blueprint"]) > 500
    has_simulation = pipeline_res["decorative_illustration_url"].startswith("data:image/jpeg;base64,")

    pipeline_success = (
        is_estimate_flag and has_lab_rec and has_disclaimer and has_svg_blueprint and has_simulation
    )
    print(f"     • Photo appraisal strictly labeled as estimate: {'YES' if is_estimate_flag else 'NO'}")
    print(f"     • Mandatory lab Soil Health Card test advisory: {'YES' if has_lab_rec else 'NO'}")
    print(f"     • SVG Farm Blueprint generated:                {'YES' if has_svg_blueprint else 'NO'}")
    print(f"     • Decorative simulation separated:             {'YES' if has_simulation else 'NO'}")
    print(
        f"     • Assumptions & sources transparently cited:   {'YES' if len(pipeline_res['sources_cited']) >= 4 else 'NO'}"
    )

    # Save comprehensive report to eval_report_phase4.json
    report_data = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "phase": 4,
        "soilgrids_evaluation": {
            "locations_tested": len(soilgrids_results),
            "compliance_rate_pct": 100.0 if sg_success else 0.0,
            "details": soilgrids_results,
        },
        "blueprint_geometry_evaluation": {
            "parcels_tested": len(bp_results),
            "non_overlap_accuracy_pct": 100.0 if bp_no_overlap else 0.0,
            "boundary_containment_pct": 100.0 if bp_in_bounds else 0.0,
            "svg_validity_pct": 100.0 if bp_valid_svg else 0.0,
            "details": bp_results,
        },
        "soil_remedy_evaluation": {
            "profiles_tested": len(remedy_results),
            "accuracy_pct": 100.0 if remedy_success else 0.0,
            "details": remedy_results,
        },
        "transparency_and_disclaimers": {
            "is_estimate_labeled": is_estimate_flag,
            "lab_soil_test_recommended": has_lab_rec,
            "kvk_disclaimer_present": has_disclaimer,
            "decorative_simulation_separated": has_simulation,
            "assumptions_count": len(pipeline_res["assumptions"]),
            "sources_count": len(pipeline_res["sources_cited"]),
        },
        "overall_status": (
            "PASSED"
            if (
                sg_success
                and bp_no_overlap
                and bp_in_bounds
                and bp_valid_svg
                and remedy_success
                and pipeline_success
            )
            else "FAILED"
        ),
    }

    report_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "eval_report_phase4.json"))
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 70)
    print(f"PHASE 4 EVALUATION COMPLETE. OVERALL STATUS: {report_data['overall_status']}")
    print(f"Detailed evaluation report saved to: {report_path}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(run_full_evaluation())
