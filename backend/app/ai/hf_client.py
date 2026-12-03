"""The single Hugging Face HTTP client. Every call to a hosted model goes through here."""

import asyncio
from typing import Any

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def hf_enabled() -> bool:
    return bool(settings.hf_token.strip())


def _headers(content_type: str | None = None) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {settings.hf_token.strip()}"}
    if content_type:
        headers["Content-Type"] = content_type
    return headers


async def post_model(
    model: str,
    *,
    json: Any = None,
    content: bytes | None = None,
    content_type: str | None = None,
    timeout: float = 20.0,
) -> httpx.Response | None:
    """POST to a model on HF Inference. Retries once if the model is loading (503)."""
    if not hf_enabled():
        return None
    url = f"{settings.hf_inference_base_url.rstrip('/')}/{model}"
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            for attempt in (1, 2):
                resp = await client.post(url, headers=_headers(content_type), json=json, content=content)
                if resp.status_code == 503 and attempt == 1:
                    await asyncio.sleep(3)
                    continue
                if resp.status_code != 200:
                    logger.warning(f"HF {model} -> HTTP {resp.status_code}: {resp.text[:160]}")
                    return None
                return resp
    except httpx.HTTPError as exc:
        logger.warning(f"HF {model} request failed: {exc}")
    return None


async def chat(
    model: str,
    messages: list[dict[str, Any]],
    *,
    max_tokens: int = 700,
    temperature: float = 0.2,
    timeout: float = 30.0,
) -> str | None:
    """OpenAI-compatible chat completion via the HF router. Returns the text or None."""
    if not hf_enabled():
        return None
    payload = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(settings.hf_chat_url, headers=_headers("application/json"), json=payload)
        if resp.status_code != 200:
            logger.warning(f"HF chat {model} -> HTTP {resp.status_code}: {resp.text[:160]}")
            return None
        choices = resp.json().get("choices") or []
        text = ((choices[0].get("message") or {}).get("content") or "").strip() if choices else ""
        return text or None
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning(f"HF chat {model} failed: {exc}")
        return None
