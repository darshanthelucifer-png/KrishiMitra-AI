import sys
import os
sys.path.insert(0, os.path.abspath("."))
import time
import httpx
from app.core.config import settings

print(f"HF Token present: {bool(settings.hf_token)}", flush=True)
print(f"VLM model: {settings.vlm_model}", flush=True)
print(f"Vision classifier model: {settings.vision_classifier_model}", flush=True)

# 1. Check local backend server
try:
    with httpx.Client(timeout=3.0) as client:
        r = client.get("http://127.0.0.1:8000/api/health")
        print(f"Backend http://127.0.0.1:8000/api/health -> {r.status_code} {r.text}", flush=True)
except Exception as e:
    print(f"Backend not responding on port 8000: {e}", flush=True)

# 2. Test HF vision classifier with a synthetic image
from PIL import Image
import io
img = Image.new("RGB", (224, 224), color=(34, 139, 34))
buf = io.BytesIO()
img.save(buf, format="JPEG")
img_bytes = buf.getvalue()

token = settings.hf_token.strip()
if token:
    url = f"https://router.huggingface.co/hf-inference/models/{settings.vision_classifier_model}"
    headers = {"Authorization": f"Bearer {token}"}
    t0 = time.time()
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.post(url, headers=headers, content=img_bytes)
            print(f"HF Vision Classifier response ({time.time()-t0:.2f}s): {resp.status_code}", flush=True)
            print(f"Response text: {resp.text[:300]}", flush=True)
    except Exception as e:
        print(f"HF Vision Classifier error: {e}", flush=True)
