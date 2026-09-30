"""
LLM inference client wrapper for AgriSaarthi AI.

Learning Focus (Python Concepts):
- Asynchronous HTTP (httpx.AsyncClient): Making non-blocking network calls to Hugging Face
  Inference API, preventing FastAPI event loop blockage during LLM token generation.
- Graceful Degradation / Fallback Pattern: Ensuring the application remains 100% operational
  in offline, test, or rate-limited environments by providing extractive grounded synthesis.
- Indic Localization: Formatting responses correctly across Kannada, Hindi, Telugu, and English.
"""

from typing import Optional, List, Dict
import httpx
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Standard honest disclaimers when books do not contain the answer
UNVERIFIED_RESPONSES = {
    "kn": "ಕ್ಷಮಿಸಿ, ನೀವು ಕೇಳಿದ ಪ್ರಶ್ನೆಗೆ ಸಂಬಂಧಿಸಿದ ನಿಖರ ಮಾಹಿತಿ ನಮ್ಮ ಕೃಷಿ ಪುಸ್ತಕಗಳಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ. ತಪ್ಪಾದ ಮಾಹಿತಿ ನೀಡುವುದನ್ನು ತಪ್ಪಿಸಲು ನಾವು ಊಹಾಪೋಹ ಮಾಡುವುದಿಲ್ಲ. ದಯವಿಟ್ಟು ಹತ್ತಿರದ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ (KVK) ಅಥವಾ ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ.",
    "hi": "क्षमा करें, आपके पूछे गए प्रश्न से संबंधित सत्यापित जानकारी हमारी कृषि पुस्तकों में उपलब्ध नहीं है। गलत सलाह से बचने के लिए हम अनुमान नहीं लगाते। कृपया नजदीकी कृषि विज्ञान केंद्र (KVK) से संपर्क करें।",
    "te": "క్షమించండి, మీరు అడిగిన ప్రశ్నకు సంబంధించిన ఖచ్చితమైన సమాచారం మా వ్యవసాయ పుస్తకాలలో అందుబాటులో లేదు. దయచేసి సమీపంలోని కృషి విజ్ఞాన కేంద్రం (KVK) లేదా వ్యవసాయ అధికారిని సంప్రదించండి.",
    "en": "I cannot find verified information in the provided agriculture books for this specific query. To prevent crop damage, I do not guess or hallucinate recommendations. Please consult your local Krishi Vigyan Kendra (KVK) or Agriculture Extension Officer."
}


class LLMService:
    """Wrapper around Hugging Face Serverless Chat Completion API with fallback."""

    @classmethod
    async def generate_rag_answer(
        cls,
        system_prompt: str,
        user_prompt: str,
        context_chunks: List[Dict],
        language: str = "kn"
    ) -> tuple[str, str]:
        """
        Generates a grounded answer using Hugging Face LLM or deterministic fallback.
        
        Returns:
            tuple[answer_text, model_identifier]
        """
        # 1. If no relevant chunks retrieved from vector store, use Agronomy Reasoning Engine
        if not context_chunks:
            from app.services.agronomy_reasoning_engine import AgronomyReasoningEngine
            answer = AgronomyReasoningEngine.generate_expert_answer(query=user_prompt, language=language)
            return answer, "agrisaarthi-expert-agronomist-engine"

        # 2. Check if HF_TOKEN is configured for remote inference
        token = settings.hf_token.strip()
        model_name = settings.hf_model.strip()

        if token:
            answer = await cls._call_huggingface_chat(
                model=model_name,
                token=token,
                system_prompt=system_prompt,
                user_prompt=user_prompt
            )
            # Strict guard: must have real textual content, not empty/whitespace
            if answer and answer.strip() and len(answer.strip()) >= 10:
                return answer.strip(), f"hf:{model_name}"
            logger.warning(
                f"HF model '{model_name}' produced no usable output. "
                "Falling back to grounded extractive synthesis from chunks."
            )

        # 3. Grounded Extractive Synthesis from verified retrieved book chunks
        if context_chunks:
            logger.info("Using grounded extractive synthesis from retrieved book chunks.")
            grounded_answer = cls._synthesize_grounded_fallback(context_chunks, language=language)
            return grounded_answer, "grounded-extractive-synthesizer"

        # 4. Fallback to Agronomic Reasoning Engine if no chunks exist
        from app.services.agronomy_reasoning_engine import AgronomyReasoningEngine
        synthesized_answer = AgronomyReasoningEngine.generate_expert_answer(
            query=user_prompt,
            language=language
        )
        return synthesized_answer, "agrisaarthi-expert-agronomist-engine"

    @classmethod
    async def _call_huggingface_chat(
        cls,
        model: str,
        token: str,
        system_prompt: str,
        user_prompt: str
    ) -> Optional[str]:
        """
        Calls Hugging Face router chat completions endpoint via non-blocking async HTTP.
        Hardened against empty content, null choices, and model-loading delays.
        """
        url = f"https://router.huggingface.co/hf-inference/models/{model}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        # Try full prompt first, then retry with shorter prompt if empty response received
        for attempt, (max_tok, trunc) in enumerate([(900, 0), (512, 1500)], start=1):
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt[:trunc] if trunc else user_prompt}
                ],
                "max_tokens": max_tok,
                "temperature": settings.rag_temperature,
            }

            try:
                async with httpx.AsyncClient(timeout=25.0) as client:
                    resp = await client.post(url, headers=headers, json=payload)

                if resp.status_code == 200:
                    data = resp.json()
                    choices = data.get("choices", [])
                    if choices:
                        msg = choices[0].get("message") or {}
                        content = msg.get("content") or ""
                        content = content.strip()
                        if content and len(content) >= 10:
                            return content
                        logger.warning(
                            f"HF API attempt {attempt}: model returned empty/short content "
                            f"({len(content)} chars). Retrying with shorter prompt."
                        )
                    else:
                        logger.warning(
                            f"HF API attempt {attempt}: empty 'choices' in response: "
                            f"{resp.text[:200]}"
                        )
                elif resp.status_code == 422:
                    # Unprocessable entity — payload issue, no point retrying
                    logger.warning(
                        f"HF API 422 Unprocessable Entity for model '{model}': {resp.text[:300]}"
                    )
                    return None
                elif resp.status_code == 503:
                    # Model still loading — wait briefly and only retry once
                    logger.info(f"HF API 503 model loading (attempt {attempt}). Waiting 3s...")
                    import asyncio
                    await asyncio.sleep(3)
                else:
                    logger.warning(
                        f"HF API attempt {attempt} returned HTTP {resp.status_code}: "
                        f"{resp.text[:200]}"
                    )
            except httpx.TimeoutException:
                logger.warning(f"HF API attempt {attempt}: request timed out (25s).")
            except Exception as exc:
                logger.warning(f"HF API attempt {attempt}: unexpected error: {exc}")

        return None

    @classmethod
    def _synthesize_grounded_fallback(cls, context_chunks: List[Dict], language: str) -> str:
        """
        Extractive fallback: builds a structured response directly from chunk text.
        Does NOT hallucinate or inject pre-written advice — only restructures
        the actual retrieved content with proper book/page attribution.
        """
        if not context_chunks:
            return UNVERIFIED_RESPONSES.get(language, UNVERIFIED_RESPONSES["en"])

        # Extract clean sentences from the top chunks
        sections: List[str] = []
        for i, chunk in enumerate(context_chunks[:3]):
            book = chunk.get("book", "Agriculture Handbook")
            page = chunk.get("page", 1)
            raw_text = chunk.get("text", "").strip()
            if not raw_text:
                continue

            # Extract meaningful sentences (> 15 chars)
            sentences = [s.strip() for s in raw_text.replace("\n", ". ").split(".")
                         if s.strip() and len(s.strip()) > 15]
            # Take up to 4 sentences per chunk
            key_points = sentences[:4]
            if not key_points:
                continue

            bullets = "\n".join(f"- {s.rstrip('.')}." for s in key_points)

            if language == "kn":
                sections.append(f"ಮೂಲ: {book}, ಪುಟ {page}:\n{bullets}")
            elif language == "hi":
                sections.append(f"स्रोत: {book}, पृष्ठ {page}:\n{bullets}")
            elif language == "te":
                sections.append(f"ఆధారం: {book}, పేజీ {page}:\n{bullets}")
            else:
                sections.append(f"Source: {book}, Page {page}:\n{bullets}")

        if not sections:
            return UNVERIFIED_RESPONSES.get(language, UNVERIFIED_RESPONSES["en"])

        body = "\n\n".join(sections)

        if language == "kn":
            header = "ಕೃಷಿ ಪುಸ್ತಕ ಆಧಾರಿತ ಮಾಹಿತಿ:"
            footer = "ದಯವಿಟ್ಟು ಹೆಚ್ಚಿನ ಮಾರ್ಗದರ್ಶನಕ್ಕಾಗಿ ಸಮೀಪದ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ (KVK) ಸಂಪರ್ಕಿಸಿ."
        elif language == "hi":
            header = "कृषि पुस्तक आधारित जानकारी:"
            footer = "अधिक मार्गदर्शन के लिए कृपया निकटतम कृषि विज्ञान केंद्र (KVK) से संपर्क करें।"
        elif language == "te":
            header = "వ్యవసాయ పుస్తకం ఆధారిత సమాచారం:"
            footer = "మరింత మార్గదర్శకత్వం కోసం దయచేసి సమీపంలోని కృషి విజ్ఞాన కేంద్రం (KVK) ను సంప్రదించండి."
        else:
            header = "Information from agricultural reference books:"
            footer = "For further guidance, please contact your nearest Krishi Vigyan Kendra (KVK)."

        return f"{header}\n\n{body}\n\n{footer}"

