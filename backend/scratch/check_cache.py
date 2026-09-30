import os
cache_dir = os.path.expanduser("~/.cache/huggingface/hub")
print("HF CACHE DIR:", cache_dir, "EXISTS:", os.path.exists(cache_dir), flush=True)
if os.path.exists(cache_dir):
    for item in os.listdir(cache_dir):
        print(" -", item, flush=True)
