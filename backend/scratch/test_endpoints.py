import sys
import os
sys.path.insert(0, os.path.abspath("."))
import time
import httpx
from app.core.config import settings

token = settings.hf_token.strip()
endpoints = [
    f"https://api-inference.huggingface.co/models/{settings.vision_classifier_model}",
    f"https://router.huggingface.co/hf-inference/models/{settings.vision_classifier_model}",
    f"https://api-inference.huggingface.co/models/{settings.hf_model}",
]

from PIL import Image
import io
img = Image.new("RGB", (224, 224), color=(34, 139, 34))
buf = io.BytesIO()
img.save(buf, format="JPEG")
img_bytes = buf.getvalue()

for ep in endpoints:
    for auth in [True, False]:
        headers = {"Authorization": f"Bearer {token}"} if auth else {}
        try:
            with httpx.Client(timeout=6.0) as client:
                r = client.post(ep, headers=headers, content=img_bytes)
                print(f"Endpoint: {ep} | Auth: {auth} -> {r.status_code} {r.text[:150]}", flush=True)
        except Exception as e:
            print(f"Endpoint: {ep} | Auth: {auth} -> Error: {e}", flush=True)
