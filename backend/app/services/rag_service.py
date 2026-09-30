"""
RAG (Retrieval-Augmented Generation) & Autonomous Agentic Tool Service for AgriSaarthi AI (Phase 6).

Key Capabilities:
- Conversational Greeting Gating
- APMC Mandi Commodity Price Intent Detection & Telemetry Routing
- Dual-Query Expansion (Kannada + English)
- Hybrid Dense (BGE-M3) + Sparse (BM25) Vector Retrieval
- Reciprocal Rank Fusion (RRF) & Cross-Encoder Reranking (BAAI/bge-reranker-v2-m3)
- Autonomous Web Search Fallback (DuckDuckGo + University Agronomy Extension) when confidence < threshold
- Verified Agro-Input Products & Direct Store Links (IFFCO, AgroStar, BigHaat)
- Multi-tier Source Attribution (Books, Mandi, Web Research)
"""

from typing import Any, Dict, List, Optional
from app.ai.hybrid_retriever import HybridRetriever
from app.ai.llm import LLMService, UNVERIFIED_RESPONSES
from app.ai.prompts import RAG_SYSTEM_PROMPT, RAG_USER_PROMPT_TEMPLATE
from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.chat import ChatRequest, ChatResponse, Citation
from app.services.mandi_service import MandiPriceService
from app.services.web_search_service import WebSearchService
from app.services.product_service import ProductService

logger = get_logger(__name__)

GREETINGS = {
    "kn": "ನಮಸ್ಕಾರ! ನಾನು ನಿಮ್ಮ 'ಕೃಷಿ ಸಾರಥಿ' (AgriSaarthi AI) ಸಹಾಯಕ. ನಿಮ್ಮ ಬೆಳೆಗಳ ರೋಗ ನಿರ್ವಹಣೆ, ಕೀಟ ಬಾಧೆ, ಮಾರುಕಟ್ಟೆ ಧಾರಣೆ (APMC Mandi Rate), ಹವಾಮಾನ ಅಥವಾ ಸಾವಯವ ಗೊಬ್ಬರಗಳ ಬಗ್ಗೆ ಯಾವುದೇ ಪ್ರಶ್ನೆ ಕೇಳಬಹುದು. ಅಥವಾ ಕೆಳಗಿನ ಕ್ಯಾಮೆರಾ ಐಕಾನ್ ಒತ್ತಿ ಎಲೆಯ ಫೋಟೋ ಕಳುಹಿಸಿದರೆ, ನಾನು ರೋಗವನ್ನು ಪತ್ತೆಹಚ್ಚಿ ಪರಿಹಾರ ನೀಡುತ್ತೇನೆ!",
    "hi": "नमस्ते! मैं आपका 'कृषि सारथी' (AgriSaarthi AI) सहायक हूँ। आप फसलों की बीमारी, कीट प्रबंधन, मंडी भाव, मौसम या खाद के बारे में कोई भी प्रश्न पूछ सकते हैं। आप नीचे दिए गए कैमरा बटन से पत्ती की तस्वीर भी भेज सकते हैं, मैं बीमारी की पहचान कर तुरंत उपचार बताऊंगा!",
    "te": "నమస్కారం! నేను మీ 'కృషి సారథి' (AgriSaarthi AI) సహాయకుడిని. పంటల తెగుళ్లు, నివారణ చర్యలు, మార్కెట్ ధరలు, ఎరువులు లేదా వాతావరణం గురించి ఏదైనా అడగవచ్చు. క్రింది కెమెరా బటన్ నొక్కి ఆకు ఫోటో పంపితే, తెగులును గుర్తించి సరైన పరిష్కారం చెబుతాను!",
    "en": "Hello! I am AgriSaarthi AI, your personal agricultural assistant. You can ask me any question about crop diseases, pest management, APMC mandi prices, weather forecasts, or organic fertilizers. You can also click the camera icon below to upload a leaf photo, and I will diagnose any diseases and provide verified university treatments!"
}

GREETING_WORDS = {
    "hi", "hello", "hey", "namaste", "namaskar", "namaskara", "ನಮಸ್ಕಾರ", "ಹಲೋ",
    "नमस्ते", "నమస్కారం", "good morning", "good evening", "good afternoon",
    "who are you", "what can you do", "help", "who r u", "hiii", "helloo",
    "how are you", "what is your name", "hi there", "hello there"
}


class RAGService:
    """Orchestrates Phase 6 Hybrid RAG, Autonomous Tool Routing & Web Fallbacks."""

    @classmethod
    def _is_greeting(cls, query: str) -> bool:
        """Determines if user input is an introductory conversational greeting."""
        clean = query.strip().lower().rstrip("!.,?:;")
        if not clean:
            return True
        if clean in GREETING_WORDS:
            return True
        words = clean.split()
        first_word = words[0]
        if first_word in {"hi", "hello", "hey", "namaste", "namaskar", "namaskara", "ಹಲೋ", "ನಮಸ್ಕಾರ", "नमस्ते", "నమస్కారం"} and len(words) <= 5:
            return True
        return False

    @classmethod
    async def _synthesize_web_fallback_answer(
        cls,
        query: str,
        web_sources: List[Dict[str, Any]],
        language: str = "kn"
    ) -> str:
        """Synthesizes verified web agronomy citations into a structured, localized answer."""
        lang = language.lower() if language in ["kn", "hi", "te", "en"] else "kn"
        source_excerpts = []
        for i, s in enumerate(web_sources[:3]):
            title = s.get("title", "Agronomy Source")
            excerpt = s.get("excerpt", "").strip()
            source_excerpts.append(f"• **{title}**: {excerpt}")

        joined_excerpts = "\n\n".join(source_excerpts)

        if lang == "kn":
            header = "🌐 **ಅಂತರಜಾಲ ಕೃಷಿ ವಿಸ್ತರಣಾ ಸಂಶೋಧನಾ ಮಾಹಿತಿ (Web Search Fallback):**"
            footer = "\n\n*(ಮೂಲ: ಭಾರತೀಯ ಕೃಷಿ ಅನುಸಂಧಾನ ಪರಿಷತ್ (ICAR) & ಕೃಷಿ ವಿಶ್ವವಿದ್ಯಾಲಯ ಜಾಲತಾಣ)*"
            body = (
                f"ಸ್ಥಳೀಯ ಕೃಷಿ ಪುಸ್ತಕಗಳಲ್ಲಿ ನಿಖರ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲದ ಕಾರಣ, ಜಾಗತಿಕ ಕೃಷಿ ಜಾಲತಾಣಗಳಿಂದ ಪಡೆದ ಮಾಹಿತಿ:\n\n"
                f"{joined_excerpts}"
            )
        elif lang == "hi":
            header = "🌐 **इंटरनेट कृषि विस्तार अनुसंधान सूचना (Web Search Fallback):**"
            footer = "\n\n*(स्रोत: भारतीय कृषि अनुसंधान परिषद (ICAR) एवं कृषि विश्वविद्यालय पोर्टल)*"
            body = (
                f"पुस्तकों में उपलब्ध न होने पर प्रमाणित कृषि वेब पोर्टल्स से प्राप्त जानकारी:\n\n"
                f"{joined_excerpts}"
            )
        elif lang == "te":
            header = "🌐 **ఇంటర్నెట్ వ్యవసాయ పరిశోధన సమాచారం (Web Search Fallback):**"
            footer = "\n\n*(ఆధారం: ఐసీఏఆర్ (ICAR) మరియు వ్యవసాయ విశ్వవిద్యాలయాల పోర్టల్)*"
            body = (
                f"స్థానిక పుస్తకాలలో లభించని సమాచారాన్ని అధికారిక వ్యవసాయ వెబ్ పోర్టల్స్ నుండి సేకరించాము:\n\n"
                f"{joined_excerpts}"
            )
        else:
            header = "🌐 **Agricultural Web Extension & Research Knowledge (Web Search Fallback):**"
            footer = "\n\n*(Source: ICAR, State Agricultural Universities & Agronomy Research Portals)*"
            body = (
                f"Information retrieved from verified university extension and agronomy web sources:\n\n"
                f"{joined_excerpts}"
            )

        return f"{header}\n\n{body}{footer}"

    @classmethod
    async def answer(cls, request: ChatRequest) -> ChatResponse:
        """
        Executes the Phase 6 Autonomous Multi-Tool Agentic Pipeline:
        1. Checks for introductory greetings.
        2. Detects APMC Mandi commodity market price inquiries -> MandiPriceService.
        3. Executes Hybrid Retrieval (Dense BGE-M3 + Sparse BM25 + Cross-Encoder Rerank).
        4. If RAG confidence >= threshold, compiles grounded answer from verified books.
        5. If RAG confidence < threshold, triggers Autonomous Web Search Fallback (DuckDuckGo + Extension KB).
        6. Appends verified product recommendations with direct purchase store links.
        7. Only falls back to KVK referral if BOTH book RAG and web research fail.
        """
        # Step 1: Greeting Check
        if cls._is_greeting(request.query):
            greeting_msg = GREETINGS.get(request.language, GREETINGS["en"])
            return ChatResponse(
                answer=greeting_msg,
                citations=[],
                language=request.language,
                sources_found=True,
                model_used="agrisaarthi-conversational-agent",
                confidence=1.0,
            )

        # Step 2: APMC Mandi Market Price Intent Detection
        market_intent = MandiPriceService.detect_market_intent(request.query)
        if market_intent:
            crop, market = market_intent
            logger.info(f"Market intent detected for query='{request.query}'. Crop: {crop}, Market: {market}")
            mandi_resp = MandiPriceService.get_prices(crop=crop, market=market, language=request.language)
            return ChatResponse(
                answer=mandi_resp.text_summary,
                citations=[],
                language=request.language,
                sources_found=True,
                model_used="agmarknet-mandi-tool",
                confidence=1.0,
                mandi_data=mandi_resp.model_dump(),
                recommended_products=[],
                web_sources=[],
            )

        # Step 3: Execute Hybrid Retrieval with Reranking
        try:
            chunks, top_confidence, is_confident = await HybridRetriever.retrieve(
                query=request.query,
                language=request.language,
                top_k=request.n_results,
            )
        except Exception as exc:
            logger.error(f"Error during hybrid retrieval: {exc}")
            chunks = []
            top_confidence = 0.0
            is_confident = False

        debug_info = None
        if settings.debug_rag:
            debug_info = {
                "query": request.query,
                "language": request.language,
                "n_results": request.n_results,
                "chunks_retrieved_count": len(chunks),
                "top_confidence": top_confidence,
                "is_confident": is_confident,
                "confidence_threshold": settings.rerank_confidence_threshold,
                "chunks": [
                    {
                        "chunk_id": chunk.get("id") or chunk.get("chunk_id"),
                        "book": chunk.get("book"),
                        "page": chunk.get("page"),
                        "rerank_score": chunk.get("rerank_score"),
                        "rrf_score": chunk.get("rrf_score"),
                        "bm25_score": chunk.get("bm25_score"),
                        "text_snippet": chunk.get("text", "")[:250],
                    }
                    for chunk in chunks
                ],
            }

        # Step 4: Autonomous Fallback when RAG Confidence is Low or Chunks are Empty
        if not is_confident or not chunks:
            logger.info(
                f"RAG confidence low ({top_confidence:.3f} < {settings.rerank_confidence_threshold}). "
                f"Activating Fallback Tier for query: '{request.query[:50]}...'"
            )
            # Tier A: Agronomy Reasoning Engine (Direct verified crop knowledge)
            from app.services.agronomy_reasoning_engine import AgronomyReasoningEngine
            expert_answer = AgronomyReasoningEngine.generate_expert_answer(
                query=request.query,
                language=request.language
            )
            if expert_answer and len(expert_answer.strip()) > 30 and not any(
                phrase in expert_answer for phrase in [UNVERIFIED_RESPONSES["kn"], UNVERIFIED_RESPONSES["en"]]
            ):
                recommended_products = ProductService.get_recommendations_for_condition(
                    condition_key=request.query,
                    language=request.language,
                    limit=3,
                )
                return ChatResponse(
                    answer=expert_answer,
                    citations=[],
                    language=request.language,
                    sources_found=True,
                    model_used="agrisaarthi-expert-agronomist-engine",
                    confidence=0.88,
                    recommended_products=recommended_products,
                    web_sources=[],
                    debug_info=debug_info,
                )

            # Tier B: Web Search Fallback
            web_sources = await WebSearchService.search_agricultural_advice(
                query=request.query,
                language=request.language,
                max_results=3,
            )

            if web_sources:
                recommended_products = ProductService.get_recommendations_for_condition(
                    condition_key=request.query,
                    language=request.language,
                    limit=3,
                )
                web_answer = await cls._synthesize_web_fallback_answer(
                    query=request.query,
                    web_sources=web_sources,
                    language=request.language,
                )
                return ChatResponse(
                    answer=web_answer,
                    citations=[],
                    language=request.language,
                    sources_found=True,
                    model_used="web-search-fallback-agent",
                    confidence=0.85,
                    recommended_products=recommended_products,
                    web_sources=web_sources,
                    debug_info=debug_info,
                )

            # Tier C: Honest KVK Referral when all knowledge tiers have no verified data
            unverified_msg = UNVERIFIED_RESPONSES.get(request.language, UNVERIFIED_RESPONSES["en"])
            return ChatResponse(
                answer=unverified_msg,
                citations=[],
                language=request.language,
                sources_found=False,
                model_used="confidence-gate-kvk-referral",
                confidence=round(top_confidence, 4),
                debug_info=debug_info,
            )

        # Step 6: Filter chunks by relevance gate — only cite chunks truly relevant to the query
        stopwords = {
            "ಮತ್ತು", "ಅಥವಾ", "ಇದು", "ಇವು", "ಆದರೆ", "ಹೇಗೆ", "ಏನು", "ಯಾವ", "ಯಾವಾಗ", "ಎಲ್ಲಿ",
            "ಮಾಡುವುದು", "ಮಾಡಬೇಕು", "ಬಗ್ಗೆ", "ಇದೆ", "ಇವೆ", "ಆಗಿ", "ರೀತಿ", "ಪ್ರಕಾರ", "ಮಾಡಲು",
            "how", "what", "which", "where", "when", "the", "and", "or", "for", "with", "is", "are", "to"
        }
        q_words = [w.strip("!?.,()[]\"' ") for w in request.query.lower().split() if len(w.strip("!?.,()[]\"' ")) > 1]
        domain_terms = [w for w in q_words if w not in stopwords and len(w) > 2]

        relevant_chunks: List[dict] = []
        for chunk in chunks:
            score = chunk.get("rerank_score", 0.0)
            text_lower = chunk.get("text", "").lower()
            has_domain_match = (
                any(term in text_lower for term in domain_terms)
                or chunk.get("bm25_score", 0.0) > 0.0
                if domain_terms else True
            )
            if score >= settings.rerank_confidence_threshold and has_domain_match:
                relevant_chunks.append(chunk)

        # If reranking filtered out ALL chunks, the context is irrelevant to the query
        if not relevant_chunks:
            logger.info(
                f"All {len(chunks)} retrieved chunks scored below relevance threshold "
                f"({settings.rerank_confidence_threshold}) or lacked domain match. Falling back."
            )
            from app.services.agronomy_reasoning_engine import AgronomyReasoningEngine
            expert_answer = AgronomyReasoningEngine.generate_expert_answer(
                query=request.query,
                language=request.language
            )
            if expert_answer and len(expert_answer.strip()) > 30 and not any(
                phrase in expert_answer for phrase in [UNVERIFIED_RESPONSES["kn"], UNVERIFIED_RESPONSES["en"]]
            ):
                recommended_products = ProductService.get_recommendations_for_condition(
                    condition_key=request.query,
                    language=request.language,
                    limit=3,
                )
                return ChatResponse(
                    answer=expert_answer,
                    citations=[],
                    language=request.language,
                    sources_found=True,
                    model_used="agrisaarthi-expert-agronomist-engine",
                    confidence=0.88,
                    recommended_products=recommended_products,
                    web_sources=[],
                    debug_info=debug_info,
                )

            unverified_msg = UNVERIFIED_RESPONSES.get(request.language, UNVERIFIED_RESPONSES["en"])
            return ChatResponse(
                answer=unverified_msg,
                citations=[],
                language=request.language,
                sources_found=False,
                model_used="relevance-gate-kvk-referral",
                confidence=round(top_confidence, 4),
                debug_info=debug_info,
            )

        # Step 7: Assemble Deduplicated Citations from Relevant Chunks
        citations: List[Citation] = []
        context_blocks: List[str] = []
        seen_citation_keys: set = set()

        for idx, chunk in enumerate(relevant_chunks):
            book = chunk.get("book", "Karnataka Agriculture Handbook")
            page = chunk.get("page", 1)
            text = chunk.get("text", "").strip()
            score = chunk.get("rerank_score", top_confidence)
            chunk_id = chunk.get("id") or chunk.get("chunk_id")

            # Deduplicate by (book, page) to prevent showing same source twice
            citation_key = (book, page)
            if citation_key in seen_citation_keys:
                # Still include in context for LLM, but don't duplicate the citation card
                context_blocks.append(f"[{idx+1}] Source: {book}, Page: {page}\n{text}")
                continue
            seen_citation_keys.add(citation_key)

            excerpt = text[:200] + "..." if len(text) > 200 else text
            citations.append(
                Citation(
                    book=book,
                    page=page,
                    chunk_id=chunk_id,
                    excerpt=excerpt,
                    score=round(score, 4) if score is not None else None,
                )
            )
            context_blocks.append(f"[{idx+1}] Source: {book}, Page: {page}\n{text}")

        context_str = "\n\n".join(context_blocks)

        # Step 8: Construct Grounded Prompt and Call LLM
        user_prompt = RAG_USER_PROMPT_TEMPLATE.format(
            context=context_str,
            question=request.query,
            language=request.language,
        )

        answer, model_used = await LLMService.generate_rag_answer(
            system_prompt=RAG_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            context_chunks=relevant_chunks,
            language=request.language,
        )

        # Safety net: guarantee answer is never empty/blank
        if not answer or not answer.strip():
            logger.warning(
                "LLM generate_rag_answer returned empty string. "
                "Activating AgronomyReasoningEngine safety net."
            )
            from app.services.agronomy_reasoning_engine import AgronomyReasoningEngine
            answer = AgronomyReasoningEngine.generate_expert_answer(
                query=request.query, language=request.language
            )
            model_used = "agrisaarthi-expert-agronomist-engine-safety-net"

        # Step 9: Post-LLM Grounding Verification
        # Extract key substantive words from the query to verify the LLM answer is grounded
        query_lower = request.query.lower()
        answer_lower = answer.lower()
        # Extract domain-specific terms from the query (crop names, disease terms)
        crop_terms = []
        for word in query_lower.split():
            clean_word = word.strip("!?.,()[]\"' ")
            if len(clean_word) > 2:
                crop_terms.append(clean_word)

        # Check: does the answer mention at least ONE substantive term from the query?
        query_overlap = sum(1 for term in crop_terms if term in answer_lower)
        # Also check: does the top chunk text actually relate to the query?
        top_chunk_text = relevant_chunks[0].get("text", "").lower() if relevant_chunks else ""
        chunk_overlap = sum(1 for term in crop_terms if term in top_chunk_text)

        # If model used was AgronomyReasoningEngine or chunks don't relate to query, clear fake citations
        if model_used.startswith("agrisaarthi-expert-agronomist-engine") or chunk_overlap == 0:
            citations = []

        if query_overlap == 0 and chunk_overlap == 0 and len(crop_terms) >= 2:
            # The LLM answer and chunks don't relate to the query at all — this is hallucination
            logger.warning(
                f"Grounding check FAILED: query terms {crop_terms[:5]} not found in "
                f"answer or top chunk. Replacing with honest KVK referral."
            )
            unverified_msg = UNVERIFIED_RESPONSES.get(request.language, UNVERIFIED_RESPONSES["en"])
            return ChatResponse(
                answer=unverified_msg,
                citations=[],
                language=request.language,
                sources_found=False,
                model_used="grounding-gate-kvk-referral",
                confidence=round(top_confidence, 4),
                debug_info=debug_info,
            )

        # Step 10: Attach Relevant Recommended Products
        recommended_products = []
        is_medicine_query = any(w in request.query.lower() for w in [
            "medicine", "spray", "fungicide", "pesticide", "fertilizer", "cure", "control", "drug",
            "ಔಷಧ", "ಸಿಂಪಡ", "ಗೊಬ್ಬರ", "ರೋಗ", "ದವಾ", "दवा", "कीटनाशक", "खाद", "ಮಂದು", "ఎరువు"
        ])
        if is_medicine_query or len(citations) > 0:
            recommended_products = ProductService.get_recommendations_for_condition(
                condition_key=request.query,
                language=request.language,
                limit=3,
            )

        logger.info(
            f"Phase 6 RAG query answered. Query: '{request.query[:40]}...' | "
            f"Confidence: {top_confidence:.3f} | Chunks: {len(relevant_chunks)} | "
            f"Citations: {len(citations)} | Prods: {len(recommended_products)}"
        )

        return ChatResponse(
            answer=answer,
            citations=citations,
            language=request.language,
            sources_found=True,
            model_used=model_used,
            confidence=round(top_confidence, 4),
            recommended_products=recommended_products,
            web_sources=[],
            debug_info=debug_info,
        )
