"""Leaf photo understanding through hosted models only.

- classify(): the plant-disease classifier's top-3 labels with the model's own scores.
- describe_symptoms(): a vision-language model describes what is visible (no diagnosis).

There is deliberately no local "pixel colour" fallback: guessing a disease from colour ratios and
showing it with a confidence number misleads farmers. If the classifier is down, callers say so.
"""

import base64
import re
from dataclasses import dataclass

from app.ai import hf_client
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class Prediction:
    label: str  # raw model label, e.g. "Tomato___Early_blight"
    crop: str | None
    disease: str
    score: float

    @property
    def is_healthy(self) -> bool:
        return "healthy" in self.disease.lower()


def parse_label(label: str) -> tuple[str | None, str]:
    """'Tomato___Early_blight' -> ('Tomato', 'Early blight'); 'Tomato with Late Blight' likewise."""
    clean = label.replace(",", " ").strip()
    healthy = re.fullmatch(r"Healthy (.+?)(?: Plant)?", clean)
    if healthy:
        return healthy.group(1).strip(), "Healthy"
    for sep in ("___", " with ", "__"):
        if sep in clean:
            crop, disease = clean.split(sep, 1)
            return (crop.replace("_", " ").strip().title(), disease.replace("_", " ").strip().capitalize())
    return None, clean.replace("_", " ").strip().capitalize()


async def classify(image_bytes: bytes, top_k: int = 3) -> list[Prediction] | None:
    """Top-k predictions from settings.vision_classifier_model, or None if it is unavailable."""
    resp = await hf_client.post_model(
        settings.vision_classifier_model, content=image_bytes, content_type="image/jpeg", timeout=30.0
    )
    if resp is None:
        return None
    try:
        results = resp.json()
    except ValueError:
        return None
    if isinstance(results, list) and results and isinstance(results[0], list):
        results = results[0]
    if not (isinstance(results, list) and results and isinstance(results[0], dict)):
        logger.warning(f"Unexpected classifier response: {str(results)[:200]}")
        return None
    ranked = sorted(results, key=lambda r: r.get("score", 0.0), reverse=True)[:top_k]
    out = []
    for r in ranked:
        crop, disease = parse_label(str(r.get("label", "")))
        out.append(Prediction(str(r.get("label", "")), crop, disease, round(float(r.get("score", 0.0)), 4)))
    return out


SYMPTOM_PROMPT = (
    "You are helping a farmer. Describe only what is visible on this leaf in 2-3 short sentences: "
    "spot shape and colour, where on the leaf, any yellowing, mould or insects. "
    "Do not name a disease and do not suggest any treatment. If this is not a plant leaf, say so."
)


async def describe_symptoms(image_bytes: bytes) -> str | None:
    """Plain-English visible symptoms from settings.vlm_model, or None if unavailable."""
    data_uri = "data:image/jpeg;base64," + base64.b64encode(image_bytes).decode("ascii")
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": SYMPTOM_PROMPT},
                {"type": "image_url", "image_url": {"url": data_uri}},
            ],
        }
    ]
    return await hf_client.chat(settings.vlm_model, messages, max_tokens=160, temperature=0.1, timeout=45.0)
