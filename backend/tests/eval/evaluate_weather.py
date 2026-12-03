"""
AgriSaarthi AI - Phase 5 Benchmark & Evaluation Harness:
Multilingual Weather Advisories, Agronomic Rule Engine & TTS Voice Delivery.

Benchmarks:
1. Rule Coverage: 7 agronomic rules tested across all 4 languages (kn, hi, te, en) = 28 combinations.
2. Grammar & Anti-Hallucination: Verifies placeholders ({prob}, {rain}, {max_t}, etc.) are fully rendered with zero unrendered curly braces.
3. Spoken Advisory Word Count: Validates spoken summary stays strictly <= 30 words for fast, clear voice output.
4. Latency & Audio Output: Verifies voice streaming latency and valid WAV header format.
"""

import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
sys.stdout.reconfigure(encoding="utf-8")

from app.services.voice_service import voice_service
from app.services.weather_service import WeatherService

TEST_SCENARIOS = [
    {
        "name": "Heavy Rain & Spray Delay",
        "rule": "rain_spray_delay",
        "daily": {
            "time": ["2026-09-20", "2026-09-21"],
            "precipitation_sum": [0.0, 32.0],
            "precipitation_probability_max": [10, 85],
            "temperature_2m_max": [28.0, 27.0],
            "temperature_2m_min": [20.0, 19.5],
            "weather_code": [1, 65],
            "wind_speed_10m_max": [10.0, 14.0],
        },
        "current": {"temperature_2m": 26.0, "relative_humidity_2m": 80},
    },
    {
        "name": "High Wind & Crop Lodging",
        "rule": "wind_lodging",
        "daily": {
            "time": ["2026-09-20", "2026-09-21"],
            "precipitation_sum": [0.0, 0.0],
            "precipitation_probability_max": [10, 15],
            "temperature_2m_max": [29.0, 30.0],
            "temperature_2m_min": [20.0, 21.0],
            "weather_code": [1, 2],
            "wind_speed_10m_max": [12.0, 34.0],
        },
        "current": {"temperature_2m": 28.0, "relative_humidity_2m": 50},
    },
    {
        "name": "Heat Stress & Low Humidity",
        "rule": "heat_irrigation",
        "daily": {
            "time": ["2026-09-20", "2026-09-21"],
            "precipitation_sum": [0.0, 0.0],
            "precipitation_probability_max": [0, 5],
            "temperature_2m_max": [37.5, 38.5],
            "temperature_2m_min": [24.0, 25.0],
            "weather_code": [0, 0],
            "wind_speed_10m_max": [10.0, 12.0],
        },
        "current": {"temperature_2m": 37.0, "relative_humidity_2m": 35},
    },
    {
        "name": "Fungal Disease Blast/Blight Risk",
        "rule": "fungal_disease_risk",
        "daily": {
            "time": ["2026-09-20", "2026-09-21"],
            "precipitation_sum": [1.0, 2.0],
            "precipitation_probability_max": [30, 40],
            "temperature_2m_max": [25.5, 26.0],
            "temperature_2m_min": [19.0, 19.5],
            "weather_code": [3, 3],
            "wind_speed_10m_max": [8.0, 10.0],
        },
        "current": {"temperature_2m": 24.5, "relative_humidity_2m": 90},
    },
    {
        "name": "Extended Dry Spell",
        "rule": "dry_spell",
        "daily": {
            "time": [
                "2026-09-20",
                "2026-09-21",
                "2026-09-22",
                "2026-09-23",
                "2026-09-24",
                "2026-09-25",
                "2026-09-26",
            ],
            "precipitation_sum": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "precipitation_probability_max": [5, 10, 0, 5, 10, 15, 10],
            "temperature_2m_max": [30.0, 31.0, 30.5, 31.0, 32.0, 31.0, 31.0],
            "temperature_2m_min": [20.0, 20.0, 20.0, 21.0, 21.0, 20.0, 20.0],
            "weather_code": [0, 1, 0, 1, 0, 1, 0],
            "wind_speed_10m_max": [10.0, 12.0, 10.0, 11.0, 10.0, 12.0, 10.0],
        },
        "current": {"temperature_2m": 29.0, "relative_humidity_2m": 50},
    },
    {
        "name": "Severe Hailstorm",
        "rule": "hail_storm",
        "daily": {
            "time": ["2026-09-20", "2026-09-21"],
            "precipitation_sum": [0.0, 15.0],
            "precipitation_probability_max": [10, 60],
            "temperature_2m_max": [27.0, 26.0],
            "temperature_2m_min": [18.0, 18.0],
            "weather_code": [1, 96],
            "wind_speed_10m_max": [10.0, 28.0],
        },
        "current": {"temperature_2m": 25.0, "relative_humidity_2m": 70},
    },
    {
        "name": "Favorable Normal Weather",
        "rule": "favorable",
        "daily": {
            "time": ["2026-09-20", "2026-09-21"],
            "precipitation_sum": [0.0, 1.0],
            "precipitation_probability_max": [10, 20],
            "temperature_2m_max": [28.0, 29.0],
            "temperature_2m_min": [19.0, 19.5],
            "weather_code": [1, 1],
            "wind_speed_10m_max": [8.0, 10.0],
        },
        "current": {"temperature_2m": 26.0, "relative_humidity_2m": 60},
    },
]

LANGUAGES = ["kn", "hi", "te", "en"]


async def run_evaluation():
    print("=" * 70)
    print("AGRISAARTHI AI - PHASE 5 EVALUATION HARNESS")
    print("Multilingual Weather Advisories, Agronomic Rules & TTS Voice Output")
    print("=" * 70)

    results = []
    total_evals = 0
    passed_evals = 0

    print("\n[1/3] Benchmarking Agronomic Rule Engine across 28 Multilingual Combinations...")
    for sc in TEST_SCENARIOS:
        print(f"\n  Scenario: {sc['name']} (Rule: {sc['rule']})")
        for lang in LANGUAGES:
            total_evals += 1
            alert = WeatherService.evaluate_adverse_weather(
                daily_data=sc["daily"], current_data=sc["current"], language=lang
            )

            # Verification 1: Correct warning type
            correct_type = alert.warning_type == sc["rule"]

            # Verification 2: Zero unrendered template brackets
            rendered_clean = (
                "{" not in alert.title
                and "}" not in alert.title
                and "{" not in alert.description
                and "}" not in alert.description
                and "{" not in alert.spoken_advisory
                and "}" not in alert.spoken_advisory
            )

            # Verification 3: Spoken word count constraint <= 30 words
            word_count = len(alert.spoken_advisory.split())
            valid_length = word_count <= 30

            # Verification 4: Recommendations present
            has_recs = len(alert.recommendations) >= 1

            is_pass = correct_type and rendered_clean and valid_length and has_recs
            if is_pass:
                passed_evals += 1

            results.append(
                {
                    "scenario": sc["name"],
                    "rule": sc["rule"],
                    "language": lang,
                    "warning_type": alert.warning_type,
                    "title": alert.title,
                    "description": alert.description,
                    "spoken_advisory": alert.spoken_advisory,
                    "word_count": word_count,
                    "correct_type": correct_type,
                    "clean_render": rendered_clean,
                    "word_count_valid": valid_length,
                    "status": "PASS" if is_pass else "FAIL",
                }
            )

            print(
                f"    • [{lang.upper()}] {alert.title} | Spoken ({word_count}w): '{alert.spoken_advisory[:45]}...' -> {'PASS' if is_pass else 'FAIL'}"
            )

    rule_accuracy_pct = round((passed_evals / total_evals) * 100, 2)
    print(
        f"\n  -> Rule Accuracy & Multilingual Coverage: {passed_evals}/{total_evals} ({rule_accuracy_pct}%)"
    )

    # [2/3] Spoken Advisory Word Count Distribution
    print("\n[2/3] Analyzing Spoken Advisory Word Count Distribution (Target <= 30 words)...")
    word_counts = [r["word_count"] for r in results]
    max_wc = max(word_counts)
    avg_wc = round(sum(word_counts) / len(word_counts), 1)
    min_wc = min(word_counts)
    all_within_limit = all(r["word_count_valid"] for r in results)
    print(f"  -> Min: {min_wc} words | Avg: {avg_wc} words | Max: {max_wc} words (Strict Limit: <= 30)")
    print(f"  -> Compliance Rate: {'100% PASS' if all_within_limit else 'FAIL'}")

    # [3/3] TTS Voice Advisory Synthesis Benchmark
    print("\n[3/3] Benchmarking Emotional TTS Voice Synthesis on Kannada Weather Advisory...")
    test_kn_spoken = (
        "ಮುಂದಿನ 48 ಗಂಟೆಗಳಲ್ಲಿ ಶೇ. 85 ಮಳೆಯಾಗಲಿದೆ. ಕೀಟನಾಶಕ ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ ಹಾಗೂ ಹೊಲದ ಚರಂಡಿಗಳನ್ನು ಸ್ವಚ್ಛವಾಗಿಡಿ."
    )
    t0 = time.perf_counter()
    synth_output = await voice_service.synthesize_speech(
        text=test_kn_spoken, language="kn", emotion="calm_clear"
    )
    tts_latency_ms = round((time.perf_counter() - t0) * 1000, 2)
    has_wav_header = synth_output.audio_bytes[:4] == b"RIFF" and synth_output.audio_bytes[8:12] == b"WAVE"
    print(
        f"  -> Audio bytes: {len(synth_output.audio_bytes)} | Latency: {tts_latency_ms} ms | Cached: {synth_output.cached}"
    )
    print(f"  -> Standard WAV Header: {'VALID' if has_wav_header else 'INVALID'}")

    overall_status = (
        "PASSED" if (rule_accuracy_pct == 100.0 and all_within_limit and has_wav_header) else "FAILED"
    )

    report_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "eval_report_phase5.json"))
    report_data = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "phase": 5,
        "rule_engine_benchmark": {
            "total_combinations": total_evals,
            "passed": passed_evals,
            "accuracy_pct": rule_accuracy_pct,
            "details": results,
        },
        "spoken_advisory_metrics": {
            "min_words": min_wc,
            "avg_words": avg_wc,
            "max_words": max_wc,
            "all_within_limit": all_within_limit,
        },
        "tts_synthesis_metrics": {
            "latency_ms": tts_latency_ms,
            "wav_header_valid": has_wav_header,
            "audio_bytes": len(synth_output.audio_bytes),
        },
        "overall_status": overall_status,
    }

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 70)
    print(f"PHASE 5 EVALUATION COMPLETE. OVERALL STATUS: {overall_status}")
    print(f"Detailed evaluation report saved to: {report_path}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(run_evaluation())
