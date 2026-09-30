# Security Policy — AgriSaarthi AI

## 🛡️ Architecture & Security Model

**AgriSaarthi AI** is designed with a defense-in-depth model built around one primary principle: **Zero Secrets in the Client Application**.

1. **Client-Side Security (Web & Mobile Android APK)**:
   - **No Embedded Provider Keys**: The frontend application and shipped Android APK never call external AI, LLM, or weather providers directly (Hugging Face, Open-Meteo, etc.). Every single request routes strictly through our FastAPI backend (`App -> Backend -> External Provider`).
   - **Public Values Only**: `VITE_API_URL` (the backend's public endpoint) and `VITE_APP_CLIENT_KEY` (a bot-mitigation signature) are the only values compiled into the client.
   - **Production Stripping**: Compiler optimizations (esbuild drop `console` & `debugger`, R8/ProGuard code shrinking, resource shrinking) strip debugging logs, stack traces, and symbol tables from release builds.
   - **Android Hardening**: `allowBackup="false"` is enforced in `AndroidManifest.xml` to prevent data extraction via `adb backup`, and WebView remote debugging is strictly disabled in release builds.

2. **Backend Security**:
   - **Server-Side Key Custody**: Sensitive credentials (`HF_TOKEN`, `DATABASE_URL`, `JWT_SECRET`) reside exclusively in server environment variables (e.g. Render Dashboard) and are never committed to version control or printed in server logs.
   - **Short-Lived JWT Tokens**: Authentication uses short-lived access tokens (60 minutes) paired with a separate refresh token flow (`/api/v1/auth/refresh`).
   - **Rate Limiting (SlowAPI)**: Strict rate limits protect authentication endpoints (10/min) against brute-force attacks and AI inference endpoints against quota exhaustion.
   - **Binary Input Validation**: Uploaded leaf images and audio recordings are validated on the backend against strict size boundaries (max 10MB images, 25MB audio), MIME type whitelists, and binary magic-byte signatures.
   - **CORS Protection**: Access is restricted to explicitly configured origins and Capacitor mobile app origins (`capacitor://localhost`, `http://localhost`). Wildcard origins (`*`) are disallowed.

3. **App-Identity Header**:
   - The mobile client passes an `X-App-Client-Key` header.
   - *Security Note*: This shared key is intended for client-side obfuscation to weed out automated scrapers and bots. It does NOT represent cryptographic user authentication. Real security lives in backend JWT authentication, rate limiting, and zero secrets in the shipped client.

---

## ⚠️ Project Scope & Expectations

AgriSaarthi AI is a portfolio, learning, and demonstration project illustrating full-stack agricultural AI and multimodal engineering. While hardened against common vulnerabilities (decompilation secret harvesting, unauthorized CORS, quota-draining bots, brute-force logins), it is not a commercial enterprise banking system and does not claim to be "unhackable."

---

## 📬 Reporting a Vulnerability

If you discover a potential security vulnerability or secret leakage in this repository:
1. Please **do not** open a public GitHub issue.
2. Send an email with details and reproduction steps to the repository owner or submit a private security advisory through GitHub.
3. Vulnerabilities will be acknowledged and remediated promptly.
