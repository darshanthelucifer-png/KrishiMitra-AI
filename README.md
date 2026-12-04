# AgriSaarthi AI (ಕೃಷಿ ಸಾರಥಿ)

A voice-first farming assistant for small farmers in Karnataka. Farmers can ask questions in Kannada,
Hindi, Telugu or English, by typing or by speaking. The app answers **only from indexed agriculture
books**, with book and page sources. It also checks leaf photos for disease and gives weather alerts
for the farmer's GPS location.

> Status: a portfolio/learning project. It is not certified agronomic advice. Every answer tells the
> farmer to confirm with their local agriculture officer or KVK.

## What it does

| Feature | How it works | Honest limits |
|---|---|---|
| **Ask (chat)** | Hybrid retrieval (bge-m3 dense + BM25, RRF fusion) → bge-reranker-v2-m3 → confidence gate → the LLM answers from the retrieved passages only → the answer is translated to the farmer's language | If nothing passes the gate, it replies "not sure, contact KVK". It never answers from general knowledge. |
| **Sources** | A small collapsible "Sources (n)" line under each answer. The citations are the same chunks that were in the prompt. | Hidden when there are no sources. |
| **Voice** | Speech-to-text: indic-conformer, with Whisper as fallback. Text-to-speech: indic-parler-tts with *reassuring / calm_clear / cheerful* presets. Audio is cached by hash(text + caption + language). | If the voice model is down, the API returns 503 `voice_unavailable` and the app says so politely. There is no fake beep or fake transcript. |
| **Leaf disease** | 1. Photo pre-check (blur, light, leaf present). 2. The classifier's top 3 with **the model's own scores**. 3. A vision-language model describes the visible symptoms. 4. Advice comes from the books through the same RAG pipeline. | If the top score is below 0.60, the app asks follow-up questions and gives no treatment. If the classifier is down, the API returns 503. There are no hardcoded treatments or doses. |
| **Weather** | Open-Meteo forecast for the farmer's GPS location. Rule-based alerts use the forecast's own numbers. The day-before rain notification is a local Android notification. | The notification is scheduled when the app fetches the forecast; there is no background job. |
| **Language** | A language selector in the top bar, saved to the user's account (`PUT /auth/me/language`). | — |
| **Land planner** | Soil photo + SoilGrids → crop suggestions and a plot blueprint. | The soil reading is labelled as an estimate; the app recommends a soil test. |

Everything above can be reached from the app's UI.

## Architecture

```
Android app (React + Capacitor)  ──HTTPS + JWT──▶  FastAPI backend ──▶ Hugging Face Inference (LLM, bge-m3,
  no secrets inside                                 │  rate limits         reranker, STT, TTS, VLM, classifier)
                                                    ├─▶ ChromaDB (book chunks, bge-m3 vectors)
                                                    ├─▶ PostgreSQL (users, farmer profiles)
                                                    └─▶ Open-Meteo / SoilGrids (no keys)
```

- `backend/app/ai/hf_client.py`: the single Hugging Face client. Model IDs, URLs and thresholds come from `app/core/config.py` and environment variables.
- `backend/app/services/rag_service.py`: the grounding pipeline. It contains the greeting check, retrieval, the relevance gate (score, same crop, term overlap, dedupe), and generation with a prompt-injection guard.
- `backend/app/services/disease_service.py`: the honest diagnosis flow.

## Quick start on any computer (models run locally, no paid API)

Needs Python 3.10-3.12, Node 20+, about 5 GB free disk and 8 GB RAM.
Models run with onnxruntime (no PyTorch, no GPU).
Everything is stored inside the project folder, so clone it onto a drive with space.

```bash
python scripts/setup_local.py     # once: virtualenv, packages, models, knowledge base, npm install
python scripts/run_local.py       # backend + web app at http://localhost:5173
```

What differs in local mode (`INFERENCE_MODE=local`):

| Part | Local model | Limit |
|---|---|---|
| Search and reranking | bge-m3, bge-reranker-v2-m3 (int8) | Replies are slow on a CPU; the first question loads the models. |
| Answers | No chat LLM: the app quotes the best book passage | The books are Kannada. Kannada and English questions work; Hindi and Telugu questions usually get "not sure". |
| Voice out | MMS-TTS (kn, hi, te, en), ONNX copy | One neutral voice, no emotion presets. A long answer takes about 30 s on a laptop CPU. Licence: CC-BY-NC (non-commercial). |
| Voice in | whisper-small (int8) | Weak for Kannada and Telugu: expect wrong words. Needs 16-bit WAV (the web app converts). |
| Leaf check | The classifier only | It knows PlantVillage crops only (not ragi, paddy, arecanut); no symptom description. |

## Run locally (Hugging Face API mode)

Requirements: Python **3.11** (chromadb has no wheels for 3.13+ yet), Node 20+, and a Hugging Face token. The token must be a **fine-grained token with "Make calls to Inference Providers"** permission; without it, every model call returns 403.

**Backend:**

```bash
cd backend
python -m venv .venv && .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                                  # fill HF_TOKEN and JWT_SECRET (32+ random chars)
python scripts/ingest_books.py                        # put PDFs in ../data/books first
uvicorn app.main:app --reload
```

**Frontend:**

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

You can also run PostgreSQL, ChromaDB, the backend and the frontend together with `docker compose up --build` from the repository root.

## Tests and checks

```bash
cd backend && pytest -q && ruff check app scripts tests && black --check app scripts tests
cd frontend && npx tsc --noEmit && npm run lint && npx vitest run
python backend/tests/eval/evaluate_rag.py --pipeline hybrid   # hit-rate@5 on 50 Kannada questions
python backend/tests/eval/evaluate_disease.py                  # top-1/top-3 on your labelled leaf photos
```

Tests that need the knowledge base are marked `requires_kb` and are skipped when chromadb is not installed. Model calls are mocked in unit tests; the eval scripts call the real models.

## Build the release APK

1. Deploy the backend over HTTPS.
2. Create `frontend/.env.android` from `.env.android.example`. The build **refuses** `http://` and `localhost` URLs.
3. Keep the keystore and its passwords **outside the repository**. Put the passwords in `~/.gradle/gradle.properties`:
   ```
   RELEASE_STORE_FILE=/absolute/path/outside/repo/release.keystore
   RELEASE_STORE_PASSWORD=...
   RELEASE_KEY_ALIAS=...
   RELEASE_KEY_PASSWORD=...
   ```
4. Build:
   ```bash
   cd frontend && npm run build:android
   cd android && ./gradlew assembleRelease        # R8 minify + resource shrinking are enabled
   ```
5. Check that no secrets shipped: decompile the APK with `jadx` and grep for `hf_`, `JWT`, `postgres`, `BEGIN PRIVATE`.

## Security

See [SECURITY.md](SECURITY.md). In short: no secret ships in the app, the backend is hardened, and nothing here is claimed to be "unhackable".
