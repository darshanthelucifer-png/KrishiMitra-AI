# 🌾 AgriSaarthi AI (ಕೃಷಿ ಸಾರಥಿ / कृषि सारथी)

[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Capacitor](https://img.shields.io/badge/Capacitor-Android-119EFF?logo=capacitor&logoColor=white)](https://capacitorjs.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agent_DAG-blueviolet)](https://github.com/langchain-ai/langgraph)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-orange)](https://www.trychroma.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Enterprise-Grade Multilingual Agricultural Intelligence & Field Assistant**  
> Empowers smallholder farmers across India with hyper-local, multimodal advisory in **Kannada, Hindi, Telugu, and English** — accessible via Web PWA and hardened Android Mobile APK.

---

## 📑 Table of Contents

1. [Project Overview](#-project-overview)
2. [Key Capabilities](#-key-capabilities)
3. [System Architecture](#-system-architecture)
   - [End-to-End Architectural Diagram](#end-to-end-architectural-diagram)
   - [Component Deep Dive](#component-deep-dive)
4. [AI/ML Models & Pipeline Lineup](#-aiml-models--pipeline-lineup)
5. [Security & Production Hardening](#-security--production-hardening)
6. [Repository & Directory Structure](#-repository--directory-structure)
7. [How to Run in Terminal](#-how-to-run-in-terminal)
   - [Prerequisites](#prerequisites)
   - [Environment Configuration](#environment-configuration)
   - [Method 1: Local Terminal Run (Bare Metal)](#method-1-local-terminal-run-bare-metal)
   - [Method 2: Full Docker Compose Deployment](#method-2-full-docker-compose-deployment)
   - [Method 3: Building & Running the Android Mobile App](#method-3-building--running-the-android-mobile-app)
   - [Method 4: Running Test Suites](#method-4-running-test-suites)
8. [API Endpoints Reference](#-api-endpoints-reference)
9. [Configuration & Environment Variables](#-configuration--environment-variables)
10. [Troubleshooting & FAQ](#-troubleshooting--faq)
11. [License & Acknowledgments](#-license--acknowledgments)

---

## 🌾 Project Overview

Indian agriculture is characterized by diverse microclimates, regional language fragmentation, and limited access to qualified agronomy extension officers. Smallholder farmers often struggle with delayed disease identification, opaque mandi pricing, and non-scientific chemical application.

**AgriSaarthi AI** solves this by delivering an autonomous, multilingual, voice-first AI advisory companion. Built on top of peer-reviewed agronomy literature (UAS Bangalore, ICAR, KAU extension guides), real-time APMC mandi telemetry, satellite microclimate feeds, and multimodal vision models, AgriSaarthi delivers actionable, hallucination-resistant guidance directly into the hands of farmers.

---

## 🌟 Key Capabilities

* 🗣️ **Multilingual Voice-First Interface:** Complete end-to-end voice loop (Speech-to-Text → RAG reasoning → Text-to-Speech) in Kannada, Hindi, Telugu, and English with dialect and agricultural terminology normalization.
* 📚 **Hybrid Agricultural RAG:** Dual dense (`BAAI/bge-m3`) + sparse (`BM25Okapi`) vector retrieval fused with Reciprocal Rank Fusion (RRF) and cross-encoder reranking (`BAAI/bge-reranker-v2-m3`) across 20+ University extension books.
* 🌿 **Vision-Language Crop Disease Diagnostics:** Multimodal ensemble combining a 7B Vision-Language Model (`Qwen/Qwen2.5-VL-7B-Instruct`), a 38-class plant disease classifier (`MobileNetV2`), and localized RAG treatment verification.
* 🗺️ **Soil & Land Zoning Blueprint:** Dynamic farm blueprint generator pulling SoilGrids 250m physical-chemical soil profiles (pH, organic carbon, cation exchange capacity) and Open-Meteo elevation data into structured SVGs with crop rotation schedules.
* 📈 **Mandi Telemetry & Market Intelligence:** APMC market pricing telemetry, price trend analysis, and transport-distance-aware crop advisories.
* 🤖 **LangGraph Autonomous Multi-Agent DAG:** Directed Acyclic Graph orchestrating weather, mandi, agronomy, product, and synthesis nodes with strict factual guardrails.
* 🛡️ **Zero-Secret Release Hardening:** Server-only API keys, short-lived JWTs (60m) with 7-day refresh token rotation, binary magic-byte media verification, R8 ProGuard bytecode obfuscation, and signed release APK builds.

---

## 🏗️ System Architecture

### End-to-End Architectural Diagram

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                 FARMER CLIENT TIER                                     │
│     Mobile Android APK (Capacitor)  ·  Desktop / Mobile Web PWA (React 18 + Vite)      │
│         Kannada (ಕನ್ನಡ)  ·  Hindi (हिंदी)  ·  Telugu (తెలుగు)  ·  English              │
│                                                                                        │
│   ┌────────────────────┐   ┌─────────────────────┐   ┌─────────────────────────────┐   │
│   │ Audio Recorder Mic │   │ Camera / File Pick  │   │ Interactive Responsive UI   │   │
│   │  (Base64 WebM/WAV) │   │ (Field Photo JPEG)  │   │ (Mandi cards, SVG blueprint)│   │
│   └─────────┬──────────┘   └──────────┬──────────┘   └──────────────┬──────────────┘   │
└─────────────┼─────────────────────────┼─────────────────────────────┼──────────────────┘
              │                         │                             │
              ▼                         ▼                             ▼
   HTTPS REST Requests with Bearer Access Token & X-App-Client-Key Bot Deterrence Header
                                        │
┌───────────────────────────────────────▼────────────────────────────────────────────────┐
│                             FASTAPI GATEWAY & SECURITY LAYER                           │
│                                                                                        │
│   [HTTPS / HSTS Enforcement] ──► [Strict Origin CORS] ──► [SlowAPI Rate Limiter]       │
│                                                                (10/m auth, 30/m chat)  │
│   [Request Audit Logging]    ──► [JWT Auth & Refresh] ──► [Magic-Byte File Sniffer]    │
│                                   (60m access / 7d ref)    (JPEG, PNG, WebP, WAV, MP3) │
└───────────────────────────────────────┬────────────────────────────────────────────────┘
                                        │
┌───────────────────────────────────────▼────────────────────────────────────────────────┐
│                         ORCHESTRATION & AGENT TIER                                     │
│                                                                                        │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │                         RAGService (Primary Orchestrator)                      │   │
│   │                                                                                │   │
│   │  1. Greeting Short-Circuit ──► Instant language-aware welcome (0ms LLM cost)   │   │
│   │  2. Mandi Intent Detector  ──► APMC telemetry database route                   │   │
│   │  3. Hybrid Retrieval Engine ─► Dense (BGE-M3) + Sparse (BM25) + RRF            │   │
│   │  4. Cross-Encoder Reranker ──► Top-K semantic pruning (BGE-Reranker-v2)        │   │
│   │  5. Confidence Gate        ──► Confidence >= 0.70? LLM : Agronomy Engine Fallback│
│   │  6. Failsafe Safety Net    ──► Zero hallucination, zero empty responses        │   │
│   └───────────────────────────────────────┬────────────────────────────────────────┘   │
│                                           │                                            │
│   ┌───────────────────────────────────────▼────────────────────────────────────────┐   │
│   │                      LangGraph Autonomous Agent DAG                            │   │
│   │                                                                                │   │
│   │   [WeatherNode] ──► [MandiNode] ──► [AgronomyNode] ──► [ProductNode]           │   │
│   │                                          │                                     │   │
│   │                                          ▼                                     │   │
│   │                                   [SynthesisNode]                              │   │
│   └────────────────────────────────────────────────────────────────────────────────┘   │
└───────────────┬───────────────────────────┬────────────────────────────┬───────────────┘
                │                           │                            │
┌───────────────▼──────────────┐ ┌──────────▼──────────────┐ ┌───────────▼──────────────┐
│       AI / ML SERVICES       │ │   VECTOR RETRIEVAL DB   │ │   RELATIONAL & TELEMETRY │
│                              │ │                         │ │                          │
│ • Speech-to-Text:            │ │ • ChromaDB (Port 8001): │ │ • PostgreSQL 16:         │
│   IndicConformer / Whisper   │ │   - 20+ Extension Books │ │   - Farmer Profiles      │
│ • Text-to-Speech:            │ │   - 1024-dim BGE-M3     │ │   - Soil & Land Records  │
│   Indic-Parler-TTS / MMS     │ │   - BM25 Inverted Index │ │   - Refresh Token Hashes │
│ • Vision & Health:           │ │                         │ │   - Session History      │
│   Qwen2.5-VL-7B + MobileNetV2│ │                         │ │                          │
│ • Reasoning LLM:             │ │                         │ │ • External Telemetry:    │
│   Llama-3.1-8B-Instruct      │ │                         │ │   - Open-Meteo Weather   │
│ • Blueprint: FLUX.1-schnell  │ │                         │ │   - SoilGrids REST API   │
└──────────────────────────────┘ └─────────────────────────┘ └──────────────────────────┘
```

### Component Deep Dive

1. **Client Tier (Frontend & Mobile):**
   - Built with **React 18, TypeScript, and Vite**.
   - Encapsulated into native Android via **Capacitor 6**.
   - Shipped with production console statement stripping (`drop: ['console', 'debugger']`), zero client-side credentials, and responsive touch controls for illiterate or semi-literate usability.
2. **Security & Ingress Gateway:**
   - Powered by **FastAPI** with ASGI asynchronous processing.
   - Enforces HTTPS redirects and HSTS headers in production environments.
   - **Magic-Byte Sniffing:** Validates actual binary file headers (`FF D8 FF` for JPEG, `89 50 4E 47` for PNG, `RIFF....WAVE` for WAV, `ID3`/sync frames for MP3) before handing data to AI inference.
   - Strict Origin CORS forbidding wildcard (`*`) access when credentials are exchanged.
   - Bot deterrence via mandatory `X-App-Client-Key` header matching server secrets.
3. **Hybrid RAG & LangGraph DAG:**
   - Combines dense semantic vectors from `BAAI/bge-m3` with sparse lexical keyword matching from `rank_bm25`.
   - Results are fused via Reciprocal Rank Fusion ($RRF = \sum \frac{1}{60 + r_i}$) and rescored by a neural cross-encoder.
   - If retrieval confidence falls below 0.70, the system automatically redirects to the deterministic `AgronomyReasoningEngine` to guarantee zero hallucinations.
4. **Data Persistence Tier:**
   - **PostgreSQL 16:** Stores user accounts, bcrypt credential hashes, refresh tokens, farm location coordinates, and query logs.
   - **ChromaDB:** High-performance vector database housing segmented university agriculture handbooks with rich metadata tags (crop type, disease, treatment, season, soil type).

---

## 🤖 AI/ML Models & Pipeline Lineup

Every external model used in AgriSaarthi AI is hosted on Hugging Face Inference API or executed locally, requiring **zero paid proprietary API keys**:

| Stage | Role | Model ID | Fallback / Redundancy | Why Chosen |
|---|---|---|---|---|
| **Phase 1** | Multilingual Embeddings | `BAAI/bge-m3` | Internal BM25 | 1024-dim dense representation with native Kannada, Hindi, and Telugu tokenization |
| **Phase 1** | Cross-Encoder Reranker | `BAAI/bge-reranker-v2-m3` | RRF Rank Blender | Cross-attention scoring that eliminates irrelevant chunks before LLM synthesis |
| **Phase 1** | Primary Translation | `ai4bharat/indictrans2-indic-en-1B` | `facebook/nllb-200-distilled-600M` | State-of-the-art translation benchmarked across 22 scheduled Indian languages |
| **Phase 1** | Agricultural Reasoner | `meta-llama/Llama-3.1-8B-Instruct` | `AgronomyReasoningEngine` | High reasoning fidelity, strict instruction compliance, and strong zero-shot Kannada/Hindi output |
| **Phase 2** | Speech-to-Text (ASR) | `ai4bharat/indic-conformer-600m-multilingual` | `openai/whisper-large-v3` | Trained specifically on Indian agricultural and rural acoustic field environments |
| **Phase 2** | Text-to-Speech (TTS) | `ai4bharat/indic-parler-tts` | `facebook/mms-tts-[kan/hin/tel]` | Expressive, natural-sounding regional accents with prosody and emotion controls |
| **Phase 3** | Vision-Language (VLM) | `Qwen/Qwen2.5-VL-7B-Instruct` | Rule-based symptom parser | Extracts structured JSON symptoms, leaf spots, chlorosis, and pest presence from images |
| **Phase 3** | Disease Classifier | `linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification` | VLM Ensemble | Fast, lightweight top-3 crop pathology prediction |
| **Phase 4** | Farm Blueprint Visualizer | `black-forest-labs/FLUX.1-schnell` | Dynamic SVG Generator | Generates decorative field representations clearly watermarked as non-survey estimates |

> *Note:* All model IDs are centralized in `backend/app/core/config.py` and can be overridden via `.env` variables without code changes.

---

## 🛡️ Security & Production Hardening

AgriSaarthi AI was built according to **defense-in-depth** engineering standards:

* 🚫 **Zero Hardcoded Secrets in APK:** The Android APK contains **no Hugging Face tokens, no database URLs, no JWT secrets, and no external AI endpoints**. All traffic is brokered through the backend.
* 🔑 **Short-Lived Access + Refresh Flow:** 
  - Access Token: `60 minutes` expiry (HMAC-SHA256).
  - Refresh Token: `7 days` expiry. Refreshing occurs via the dedicated `/api/v1/auth/refresh` endpoint; refresh tokens are rejected if sent to standard API endpoints.
* 🛡️ **Binary Magic-Byte File Validation:** Uploaded images and voice recordings are verified via raw binary byte inspection before processing. Disguised executables, zip bombs, and SVG script payloads are immediately rejected with `400 Bad Request`.
* ⏱️ **Abuse & Rate Limiting (SlowAPI):**
  - Authentication routes: `10 requests/minute` (prevents brute-force credential stuffing).
  - Chat & RAG query routes: `30 requests/minute`.
  - Global API routes: `120 requests/minute`.
* 📱 **Android Release Hardening:**
  - **R8 ProGuard:** Enabled with `minifyEnabled true` and `shrinkResources true`. All dead code is stripped, and symbols are obfuscated.
  - **No Plaintext Backup:** `android:allowBackup="false"` in `AndroidManifest.xml` prevents ADB backup data extraction.
  - **Disabled WebView Debugging:** `WebView.setWebContentsDebuggingEnabled(false)` automatically enforced on non-debuggable release builds.
  - **Cryptographic Release Signing:** Release builds are signed with RSA-4096 private keystores located strictly outside git tracking.
* 🧹 **Console & Source Map Stripping:** Vite production builds strip all `console.log`, `console.debug`, and `console.warn` statements and emit no sourcemaps.

---

## 📁 Repository & Directory Structure

```
agri-saarthi/
├── .env.example                 # Root environment template
├── .env.docker.example          # Docker compose environment template
├── .gitignore                   # Multi-tier gitignore (secrets, keystores, binaries)
├── docker-compose.yml           # Multi-container orchestration (DB, Chroma, Backend, Frontend)
├── README.md                    # Project & architecture manual
├── SECURITY.md                  # Vulnerability disclosure & security posture
│
├── backend/                     # FastAPI Backend Application
│   ├── .env.example             # Backend specific env template
│   ├── Dockerfile               # Non-root secure container build
│   ├── requirements.txt         # Pinned Python dependencies
│   ├── alembic/                 # Database schema migrations
│   ├── scripts/                 # Book ingestion and evaluation scripts
│   │   ├── ingest_books.py      # PDF parsing, OCR, and ChromaDB ingestion
│   │   └── eval_rag.py          # Hit-rate@5 and RAG evaluation harness
│   ├── tests/                   # Pytest automated test suites
│   │   ├── test_auth.py         # Authentication & token unit tests
│   │   ├── test_rate_limit.py   # Rate limiting & SlowAPI tests
│   │   ├── test_hardening.py    # Magic-byte, security middleware, & refresh tests
│   │   └── eval/                # 50 Golden agricultural Q&A benchmark pairs
│   └── app/
│       ├── main.py              # Application entrypoint & middleware stack
│       ├── core/                # Configuration, security helpers, magic-byte validation
│       ├── db/                  # SQLAlchemy database session & engine
│       ├── models/              # PostgreSQL ORM entities
│       ├── schemas/             # Pydantic request/response schemas
│       ├── api/                 # REST routes (/auth, /chat, /voice, /disease, /land, etc.)
│       ├── ai/                  # Hybrid RAG, BM25, embeddings, reranker, Prompts
│       │   └── agents/          # LangGraph DAG state machine and specialized nodes
│       └── services/            # Business logic (RAG, Voice, Disease, Land, Mandi, Weather)
│
└── frontend/                    # React 18 + Capacitor Mobile Client
    ├── .env.example             # Frontend specific env template
    ├── package.json             # NPM dependencies & scripts
    ├── tsconfig.json            # Strict TypeScript configuration
    ├── vite.config.ts           # Production console stripping & bundle settings
    ├── capacitor.config.ts      # Capacitor Android native bridge configuration
    ├── nginx.conf               # Hardened reverse-proxy config for web container
    ├── src/                     # React application source code
    │   ├── components/          # UI components (ChatWindow, VoiceRecorder, MandiCard, etc.)
    │   ├── context/             # AuthContext, LanguageContext, ThemeContext
    │   ├── pages/               # App views (Dashboard, DiseaseCheck, LandZoning, MandiPrices)
    │   ├── services/            # Axios API clients (Backend proxy only)
    │   └── types/               # TypeScript interfaces & types
    └── android/                 # Android Native Gradle Project
        ├── build.gradle         # Top-level Gradle configuration
        ├── local.properties     # Local Android SDK pointers (git-ignored)
        └── app/
            ├── build.gradle     # R8 minification, resource shrinking, signing configs
            ├── proguard-rules.pro # Capacitor & JavaScript interface keep rules
            └── src/main/
                ├── AndroidManifest.xml # Permissions (Camera, Mic) & allowBackup=false
                └── java/.../MainActivity.java # Native entry with disabled WebView debug
```

---

## 💻 How to Run in Terminal

### Prerequisites

Ensure the following tools are installed on your machine:
* **Python:** `v3.11.x`
* **Node.js:** `v18.x` or `v20.x` (LTS) & `npm`
* **Docker & Docker Compose:** Docker Desktop or Docker Engine v24+
* **Git:** Version 2.40+
* **Java Development Kit (JDK):** JDK 17 (Required only for building Android APK)
* **Android SDK:** Command-line tools or Android Studio (Required only for Android APK)

---

### Environment Configuration

Before running any service, initialize your environment variables from the provided templates:

```bash
# 1. From the repository root (agri-saarthi/)
cp .env.example .env

# 2. Configure Backend environment
cp backend/.env.example backend/.env

# 3. Configure Frontend environment
cp frontend/.env.example frontend/.env
```

Open `backend/.env` in your editor and configure the necessary variables:
```ini
# Mandatory Secret Keys (Generate with: openssl rand -hex 32)
JWT_SECRET=your_generated_64_character_hex_secret_here
POSTGRES_PASSWORD=your_secure_postgres_password_here
APP_CLIENT_KEY=your_generated_client_key_here

# Hugging Face Access Token (Free tier from huggingface.co/settings/tokens)
HF_TOKEN=hf_your_free_hugging_face_token_here

# Environment Mode (set to development or production)
ENVIRONMENT=development
```

---

### Method 1: Local Terminal Run (Bare Metal)

Run the backend and frontend directly in separate terminal windows for rapid local development.

#### Step 1: Start PostgreSQL and ChromaDB Services

Using Docker Compose, start only the backing databases:
```bash
# From root directory: agri-saarthi/
docker compose up -d db chromadb
```

#### Step 2: Setup and Start the Backend

Open **Terminal 1**:
```bash
cd backend

# Create and activate Python virtual environment
# Windows (PowerShell):
python -m venv venv
.\venv\Scripts\Activate.ps1

# Linux / macOS:
python3 -m venv venv
source venv/bin/activate

# Install required dependencies
pip install --upgrade pip
pip install -r requirements.txt

# (Optional) Ingest agricultural extension books into ChromaDB
python scripts/ingest_books.py

# Launch FastAPI ASGI server with auto-reload
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
* Backend API will be available at: `http://localhost:8000`
* Interactive OpenAPI Swagger Docs: `http://localhost:8000/docs`

#### Step 3: Setup and Start the Frontend

Open **Terminal 2**:
```bash
cd frontend

# Install node dependencies
npm install

# Start Vite development server
npm run dev
```
* Frontend Web UI will be live at: `http://localhost:5173`

---

### Method 2: Full Docker Compose Deployment

To run the entire production-grade stack (PostgreSQL, ChromaDB, FastAPI Backend, and Nginx React Frontend) in isolated containers:

```bash
# From root directory: agri-saarthi/
cp .env.docker.example .env

# Build and start all 4 services in the background
docker compose up --build -d

# Check service health and logs
docker compose ps
docker compose logs -f backend
```

**Service Access Map:**
| Service | URL | Description |
|---|---|---|
| **Web Frontend** | `http://localhost:3000` | Nginx-served hardened React PWA |
| **Backend REST API** | `http://localhost:8000` | FastAPI application |
| **API Documentation** | `http://localhost:8000/docs` | Swagger UI / OpenAPI specification |
| **ChromaDB Vector Store** | `http://localhost:8001` | Multi-collection vector engine |
| **PostgreSQL Database** | `localhost:5432` | Relational database (db: `agri_saarthi`) |

To shut down the entire container stack:
```bash
docker compose down
```

---

### Method 3: Building & Running the Android Mobile App

#### Step 1: Build Frontend Web Assets & Sync to Capacitor

```bash
cd frontend

# 1. Compile production bundle (strips console.* and debuggers)
npm run build

# 2. Copy optimized assets into Android native project
npx cap copy android
npx cap sync android
```

#### Step 2: Run in Debug Mode (Emulator or USB Device)

Make sure an Android Emulator is running or a physical device with USB Debugging enabled is plugged in:
```bash
# Launch directly via Capacitor CLI
npx cap run android
```

#### Step 3: Build Signed, Obfuscated Release APK (Terminal Only)

To produce the production-hardened `app-release.apk` with R8 minification, resource shrinking, and bytecode optimization:

```bash
cd frontend/android

# Set JDK 17 environment (example for Windows Android Studio JBR):
# set JAVA_HOME=C:\Program Files\Android\Android Studio\jbr
# set PATH=%JAVA_HOME%\bin;%PATH%

# Execute Gradle release assembly
./gradlew assembleRelease \
  -PRELEASE_STORE_FILE=../release.keystore \
  -PRELEASE_STORE_PASSWORD=YourKeystorePassword \
  -PRELEASE_KEY_ALIAS=agrisaarthi-release \
  -PRELEASE_KEY_PASSWORD=YourKeyPassword
```

The signed, hardened APK will be generated at:
`frontend/android/app/build/outputs/apk/release/app-release.apk`

#### Step 4: Install Release APK via ADB

```bash
adb install -r app/build/outputs/apk/release/app-release.apk
```

---

### Method 4: Running Test Suites

AgriSaarthi AI contains unit, integration, and security verification test suites.

```bash
cd backend

# Run all test suites
pytest -v

# Run authentication and token tests only
pytest -v tests/test_auth.py

# Run rate limiting abuse tests
pytest -v tests/test_rate_limit.py

# Run security hardening tests (magic-bytes, HSTS, refresh rotation)
pytest -v tests/test_hardening.py

# Run agricultural RAG golden evaluation benchmark (Hit-Rate@5)
python scripts/eval_rag.py
```

---

## 📡 API Endpoints Reference

All endpoints are versioned under `/api/v1`.

### 🔐 Authentication (`/api/v1/auth`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/auth/register` | Register new farmer account | No |
| `POST` | `/auth/login` | Login with username/password, returns access & refresh tokens | No (Rate limit: 10/min) |
| `POST` | `/auth/refresh` | Exchange valid refresh token for a new 60-min access token | Refresh Token |
| `GET` | `/auth/me` | Fetch active user profile and farm details | Bearer Access Token |

### 💬 Advisory & Chat (`/api/v1/chat`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/chat/query` | Submit multilingual query to Hybrid RAG / LangGraph DAG | Optional / User |
| `POST` | `/chat/stream` | Server-Sent Events (SSE) streaming token output | Optional / User |

### 🎙️ Multimodal Voice (`/api/v1/voice`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/voice/query` | Upload audio file (WAV/MP3/WebM), performs STT → RAG → TTS | Optional / User |
| `POST` | `/voice/synthesize` | Convert text into regional Indic speech audio | Optional / User |

### 🌿 Disease Diagnosis (`/api/v1/disease`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/disease/diagnose` | Upload crop leaf photo (JPEG/PNG/WebP) for VLM diagnosis | Optional / User |

### 🗺️ Land & Soil Zoning (`/api/v1/land`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/land/analyze` | Submit farm boundary photo + GPS coords for blueprint generation | Optional / User |

### ⛅ Weather & Mandi Telemetry (`/api/v1/weather`, `/api/v1/mandi`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `GET` | `/weather/advisory` | Fetch microclimate weather alerts and 7-day spray windows | No |
| `GET` | `/mandi/prices` | Retrieve live APMC market prices filtered by crop and state | No |

---

## ⚙️ Configuration & Environment Variables

### Backend Settings (`backend/.env`)

| Variable | Type | Default | Description |
|---|---|---|---|
| `ENVIRONMENT` | string | `development` | `development` or `production` (enforces HTTPS) |
| `ENFORCE_HTTPS` | boolean | `false` | When true, enforces 301 HTTPS redirects and HSTS |
| `JWT_SECRET` | string | *Required* | 64-character secret for HMAC-SHA256 signature |
| `JWT_ACCESS_EXPIRY_MINUTES`| integer | `60` | Lifespan of short-lived access token |
| `JWT_REFRESH_EXPIRY_DAYS` | integer | `7` | Lifespan of long-lived refresh token |
| `APP_CLIENT_KEY` | string | *Optional* | Shared secret for `X-App-Client-Key` header verification |
| `HF_TOKEN` | string | *Optional* | Hugging Face user access token for model inference |
| `POSTGRES_SERVER` | string | `localhost` | PostgreSQL host |
| `POSTGRES_PORT` | integer | `5432` | PostgreSQL port |
| `POSTGRES_DB` | string | `agri_saarthi`| Database name |
| `POSTGRES_USER` | string | `agriuser` | Database username |
| `POSTGRES_PASSWORD` | string | *Required* | Database user password |
| `CHROMA_HOST` | string | `localhost` | ChromaDB vector store host |
| `CHROMA_PORT` | integer | `8001` | ChromaDB vector store port |
| `DEBUG_RAG` | boolean | `false` | When true, exposes chunk scores in responses |

### Frontend Settings (`frontend/.env`)

| Variable | Type | Default | Description |
|---|---|---|---|
| `VITE_API_URL` | string | `http://localhost:8000` | Backend API base URL |
| `VITE_APP_CLIENT_KEY` | string | *Optional* | Client key sent in `X-App-Client-Key` header |

---

## ❓ Troubleshooting & FAQ

### 1. `uvicorn` fails to connect to PostgreSQL
* Ensure the Docker container is running: `docker compose ps`
* Verify database connection settings in `backend/.env`. If running backend locally outside Docker, use `POSTGRES_SERVER=localhost`.

### 2. Audio uploads fail with `400 Bad Request: Unsupported audio file format`
* AgriSaarthi uses binary magic-byte inspection. Ensure the audio is recorded as standard WAV, MP3, WebM, or OGG. Raw headerless PCM streams will be rejected.

### 3. Gradle `assembleRelease` fails with `Java Home not set`
* Ensure `JAVA_HOME` points to a valid JDK 17 installation (e.g. `C:\Program Files\Android\Android Studio\jbr` on Windows).

### 4. ChromaDB is empty on first boot
* If running fresh, ingest the reference agricultural books by running `python backend/scripts/ingest_books.py`.

---

## 📄 License & Acknowledgments

* **License:** Distributed under the **MIT License**. See `LICENSE` for details.
* **Security Disclosures:** For vulnerability reporting, refer to [SECURITY.md](SECURITY.md).
* **Special Thanks:**
  - [AI4Bharat](https://ai4bharat.iitm.ac.in/) for `IndicTrans2`, `IndicConformer`, and `Indic-Parler-TTS`.
  - [University of Agricultural Sciences, Bangalore (UASB)](https://uasbangalore.edu.in/) & ICAR for open agricultural extension packages of practices.
  - [Open-Meteo](https://open-meteo.com/) and [ISRIC SoilGrids](https://www.isric.org/explore/soilgrids) for free environmental and pedological APIs.
