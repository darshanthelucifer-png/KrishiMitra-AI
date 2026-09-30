import sys
import time
from transformers import AutoImageProcessor, AutoModelForImageClassification

model_id = "linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification"
print(f"Loading {model_id}...", flush=True)
t0 = time.time()
try:
    processor = AutoImageProcessor.from_pretrained(model_id)
    model = AutoModelForImageClassification.from_pretrained(model_id)
    print(f"SUCCESS! Loaded model in {time.time()-t0:.2f}s", flush=True)
    print("Labels count:", len(model.config.id2label), flush=True)
    print("Sample labels:", [model.config.id2label[i] for i in range(min(10, len(model.config.id2label)))], flush=True)
except Exception as e:
    print(f"Failed to load: {e}", flush=True)
