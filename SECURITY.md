# Security

Goal: **no secret ships in the app, and the backend is hardened.** This project does not claim to be
"unhackable".

## What ships in the Android app

- Only public values are shipped: `VITE_API_URL` (HTTPS backend) and `VITE_APP_CLIENT_KEY`.
- `VITE_APP_CLIENT_KEY` is an app-identity header and only a speed bump against naive scripts. It is
  **not** authentication: anyone can extract it from the APK.
- The app never calls Hugging Face or any keyed provider directly. Every call goes through the backend.
- Release builds:
  - R8 minification and resource shrinking are on.
  - `console` and `debugger` statements are removed.
  - `allowBackup="false"`.
  - WebView debugging is off.
  - `cleartext: false`.
  - `npm run build:android` refuses non-HTTPS or localhost API URLs.
- The signing keystore and its passwords live outside the repository. Gradle reads them from `~/.gradle/gradle.properties`.

## Backend controls (with tests in `backend/tests/test_security.py`)

| Control | Detail |
|---|---|
| Authentication | Every chat/voice/disease/weather/land/farmer route requires a JWT. Access tokens last 30 min; refresh tokens rotate. |
| Authorization | Farmer profiles are scoped to their owner: another user's id returns 404. Clients cannot set `owner_id`. |
| Secrets | `HF_TOKEN`, `JWT_SECRET` and `DATABASE_URL` come only from the environment. In production the app refuses to start with a JWT secret shorter than 32 characters. |
| Rate limits | slowapi, per route (login and register 10/min). |
| Input limits | Request bodies over 26 MB are rejected with 413. Uploads are read in chunks with a per-type cap. MIME type and magic bytes are checked. |
| CORS | Explicit allow-list only. `*` is dropped, credentials are off. |
| Headers | `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and HSTS when HTTPS is enforced. |
| Errors | Clients get short messages. Exception text and stack traces go to the server log only. API docs are off in production. |
| Prompt injection | Retrieved text and the user's question are wrapped in tags and treated as data. The model must not reveal the prompt or keys. |

## Known limits

- The app-identity header can be extracted and replayed. Rate limits and JWTs are the real controls.
- Free Hugging Face inference has small quotas. An attacker with an account can still use up your quota within the rate limits.
- There is no per-account lockout after repeated failed logins. The only control is the per-IP rate limit.

## Reporting a vulnerability

Please report privately: open a GitHub private security advisory on this repository. Do not open a public issue.
