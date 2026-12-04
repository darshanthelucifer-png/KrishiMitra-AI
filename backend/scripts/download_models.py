"""Downloads the ONNX models for INFERENCE_MODE=local into backend/model_cache (or MODEL_DIR).

python scripts/download_models.py            # everything (about 2 GB)
python scripts/download_models.py --small    # voice and leaf check only (about 800 MB)
"""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings  # noqa: E402

# Keep download temp files next to the models, not on the system drive.
os.environ.setdefault("HF_HOME", str(settings.model_cache_path / ".hf"))

TOKENIZER = ["tokenizer.json", "config.json"]


def wanted(small: bool) -> list[tuple[str, list[str]]]:
    models = [
        (
            settings.local_tts_repo,
            [f"{c}/{f}" for c in ("kan", "hin", "tel", "eng") for f in ("model.onnx", "tokens.txt")],
        ),
        (
            settings.local_stt_model,
            TOKENIZER
            + [
                "generation_config.json",
                "onnx/encoder_model_quantized.onnx",
                "onnx/decoder_model_quantized.onnx",
            ],
        ),
        (
            settings.local_classifier_repo,
            ["config.json", "preprocessor_config.json", "onnx/model.onnx"],
        ),
    ]
    if not small:
        search = TOKENIZER + [
            "onnx/model_quantized.onnx",
            "onnx/model_quantized.onnx_data",
        ]
        models += [
            (settings.local_embedding_repo, search),
            (settings.local_reranker_repo, search),
        ]
    return models


def main() -> None:
    from huggingface_hub import snapshot_download

    parser = argparse.ArgumentParser()
    parser.add_argument("--small", action="store_true", help="skip the two search models")
    settings.model_cache_path.mkdir(parents=True, exist_ok=True)
    for repo, files in wanted(parser.parse_args().small):
        print(f"Downloading {repo} ...", flush=True)
        snapshot_download(
            repo,
            cache_dir=str(settings.model_cache_path),
            allow_patterns=files,
            token=False,
        )
    print(f"Done. Models are in {settings.model_cache_path}")


if __name__ == "__main__":
    main()
