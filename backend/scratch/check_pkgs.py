import pkg_resources
installed = sorted([f"{pkg.key}=={pkg.version}" for pkg in pkg_resources.working_set])
for p in installed:
    if any(k in p for k in ["torch", "onnx", "cv2", "pil", "fastapi", "chroma", "transformer", "scikit", "timm"]):
        print(p, flush=True)
