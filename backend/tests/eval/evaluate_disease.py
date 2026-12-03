"""Leaf-disease classifier benchmark on REAL labelled photos.

Put photos in folders named after the classifier label they should get, for example:
    data/eval_leaves/Tomato___Early_blight/img1.jpg
    data/eval_leaves/Tomato___healthy/img7.jpg
Then run:  python tests/eval/evaluate_disease.py [--dir data/eval_leaves]

Reports top-1 and top-3 accuracy and how often the confidence gate (settings.disease_min_confidence)
would have asked follow-up questions instead of answering. Needs HF_TOKEN with inference access.
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))

from app.ai import vision  # noqa: E402
from app.core.config import settings  # noqa: E402

IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".webp"}


async def run(folder: Path) -> dict:
    items = [(p.parent.name, p) for p in sorted(folder.glob("*/*")) if p.suffix.lower() in IMAGE_TYPES]
    if not items:
        print(f"No labelled photos under {folder}. See the docstring for the folder layout.")
        return {}
    top1 = top3 = gated = failed = 0
    for expected, path in items:
        preds = await vision.classify(path.read_bytes())
        if not preds:
            failed += 1
            print(f"  FAIL (model unavailable)  {path.name}")
            continue
        labels = [p.label.lower() for p in preds]
        top1 += labels[0] == expected.lower()
        top3 += expected.lower() in labels
        gated += preds[0].score < settings.disease_min_confidence
        print(
            f"  {'OK ' if labels[0] == expected.lower() else 'MISS'} {path.name}: {preds[0].label} ({preds[0].score:.2f})"
        )
    n = len(items) - failed
    report = {
        "model": settings.vision_classifier_model,
        "photos": len(items),
        "model_failures": failed,
        "top1_accuracy": round(top1 / n, 3) if n else None,
        "top3_accuracy": round(top3 / n, 3) if n else None,
        "asked_follow_up_rate": round(gated / n, 3) if n else None,
    }
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default=str(BACKEND_DIR.parent / "data" / "eval_leaves"))
    asyncio.run(run(Path(parser.parse_args().dir)))
