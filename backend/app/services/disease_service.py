"""Leaf photo -> honest diagnosis.

1. Photo pre-check (blur, light, leaf present). Bad photo -> ask for a retake; no model call.
2. Classifier top-3 with the model's own scores, plus a VLM description of visible symptoms.
3. Top score below settings.disease_min_confidence -> "uncertain": show the 3 possibilities,
   ask follow-up questions, give no treatment.
4. Confident and not healthy -> advice comes from the books through the same RAG pipeline as chat
   (same confidence gate, citations and safety note). No hardcoded treatments or doses.
"""

import asyncio

from app.ai import vision
from app.ai.image_quality import check_image_quality
from app.core.config import settings
from app.core.logging import get_logger
from app.core.messages import pick
from app.schemas.chat import ChatRequest
from app.schemas.disease import CandidateDiagnosis, DiseaseDetectionResponse
from app.services.rag_service import RAGService

logger = get_logger(__name__)


class DiagnosisUnavailableError(RuntimeError):
    """The classifier could not be reached; the API answers 503 instead of guessing."""


DISCLAIMER = {
    "kn": "ಇದು AI ಅಂದಾಜು ಮಾತ್ರ. ಔಷಧ ಸಿಂಪಡಿಸುವ ಮೊದಲು ಹೊಲದಲ್ಲಿ ಲಕ್ಷಣಗಳನ್ನು ಪರಿಶೀಲಿಸಿ ಅಥವಾ ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಕೇಳಿ.",
    "hi": "यह केवल AI अनुमान है। दवा छिड़कने से पहले खेत में लक्षण जाँचें या कृषि अधिकारी से पूछें।",
    "te": "ఇది AI అంచనా మాత్రమే. మందు పిచికారీ ముందు పొలంలో లక్షణాలు చూసుకోండి లేదా వ్యవసాయ అధికారిని అడగండి.",
    "en": "This is an AI estimate only. Check the symptoms in the field or ask an agriculture officer before spraying.",
}

FOLLOW_UP_QUESTIONS = {
    "kn": [
        "ಇದು ಯಾವ ಬೆಳೆ? ಬಿತ್ತನೆ/ನಾಟಿ ಮಾಡಿ ಎಷ್ಟು ದಿನ ಆಯಿತು?",
        "ಕಲೆಗಳು ಮಳೆ ಅಥವಾ ಇಬ್ಬನಿಯ ನಂತರ ಕಾಣಿಸಿದವೇ? ಮೇಲಿನ ಎಲೆಗಳಿಗೂ ಹರಡುತ್ತಿವೆಯೇ?",
        "ಕಾಂಡ ಅಥವಾ ಕಾಯಿಗಳ ಮೇಲೂ ಕಲೆ ಅಥವಾ ಕೊಳೆ ಇದೆಯೇ?",
        "ಎಲೆಯ ಕೆಳಭಾಗದಲ್ಲಿ ಹುಳು, ಬಿಳಿ ಪುಡಿ ಅಥವಾ ಬೂಸ್ಟ್ ಕಾಣುತ್ತಿದೆಯೇ?",
    ],
    "hi": [
        "यह कौन सी फसल है? बुवाई/रोपाई को कितने दिन हुए?",
        "क्या धब्बे बारिश या ओस के बाद दिखे? क्या ऊपर की पत्तियों पर फैल रहे हैं?",
        "क्या तने या फलों पर भी धब्बे या सड़न है?",
        "क्या पत्ती के नीचे कीड़े, सफ़ेद पाउडर या फफूंद दिख रही है?",
    ],
    "te": [
        "ఇది ఏ పంట? విత్తి/నాటి ఎన్ని రోజులు అయింది?",
        "మచ్చలు వర్షం లేదా మంచు తర్వాత కనిపించాయా? పై ఆకులకు వ్యాపిస్తున్నాయా?",
        "కాండం లేదా కాయలపై కూడా మచ్చలు లేదా కుళ్ళు ఉందా?",
        "ఆకు కింద పురుగులు, తెల్లటి పొడి లేదా బూజు కనిపిస్తోందా?",
    ],
    "en": [
        "Which crop is this, and how many days since sowing/transplanting?",
        "Did the spots appear after rain or dew? Are they spreading to upper leaves?",
        "Are there spots or rot on the stem or fruit too?",
        "Do you see insects, white powder or mould under the leaf?",
    ],
}

CONSULT_EXPERT = {
    "kn": "2 ದಿನಗಳಲ್ಲಿ ರೋಗ ವೇಗವಾಗಿ ಹರಡಿದರೆ ಅಥವಾ ಗಿಡ ಬಾಡುತ್ತಿದ್ದರೆ, ಹತ್ತಿರದ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ (KVK) ಅಥವಾ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರಕ್ಕೆ ಎಲೆಯ ಮಾದರಿ ತೆಗೆದುಕೊಂಡು ಹೋಗಿ.",
    "hi": "अगर 2 दिनों में रोग तेज़ी से फैले या पौधा मुरझाए, तो पत्ती का नमूना लेकर नज़दीकी कृषि विज्ञान केंद्र (KVK) जाएँ।",
    "te": "2 రోజుల్లో తెగులు వేగంగా వ్యాపిస్తే లేదా మొక్క వాడిపోతే, ఆకు నమూనాతో దగ్గరి కృషి విజ్ఞాన కేంద్రం (KVK) కు వెళ్లండి.",
    "en": "If it spreads quickly within 2 days or the plant wilts, take a leaf sample to your nearest Krishi Vigyan Kendra (KVK).",
}

ADVICE_QUESTION = "How to identify and manage {disease} in {crop}?"


class DiseaseService:
    @classmethod
    async def analyze_leaf(
        cls, image_bytes: bytes, filename: str = "leaf.jpg", language: str = "kn"
    ) -> DiseaseDetectionResponse:
        lang = language if language in FOLLOW_UP_QUESTIONS else "kn"
        common = {
            "language": lang,
            "disclaimer": pick(DISCLAIMER, lang),
            "when_to_consult_expert": pick(CONSULT_EXPERT, lang),
        }

        quality = check_image_quality(image_bytes, language=lang)
        if not quality.is_valid:
            return DiseaseDetectionResponse(status="retake_photo", image_quality=quality, **common)

        predictions, symptoms = await asyncio.gather(
            vision.classify(image_bytes), vision.describe_symptoms(image_bytes)
        )
        if not predictions:
            raise DiagnosisUnavailableError("plant disease classifier unavailable")

        top = predictions[0]
        causes = [
            CandidateDiagnosis(label=p.label, crop=p.crop, disease_name=p.disease, likelihood=p.score)
            for p in predictions
        ]
        result = {
            "crop": top.crop,
            "disease_name": top.disease,
            "confidence": top.score,
            "top_causes": causes,
            "symptoms": symptoms,
            "image_quality": quality,
            "model_used": settings.vision_classifier_model,
            **common,
        }

        if top.score < settings.disease_min_confidence:
            logger.info(f"Low-confidence diagnosis {top.label} ({top.score:.2f}): asking follow-ups.")
            return DiseaseDetectionResponse(
                status="uncertain", follow_up_questions=pick(FOLLOW_UP_QUESTIONS, lang), **result
            )
        if top.is_healthy:
            return DiseaseDetectionResponse(status="healthy", **result)

        rag = await RAGService.answer(
            ChatRequest(
                query=ADVICE_QUESTION.format(disease=top.disease, crop=top.crop or "the crop"),
                language=lang,
                n_results=3,
            )
        )
        return DiseaseDetectionResponse(
            status="diagnosed",
            advice=rag.answer if rag.sources_found else None,
            citations=rag.citations if rag.sources_found else [],
            follow_up_questions=[] if rag.sources_found else pick(FOLLOW_UP_QUESTIONS, lang),
            **result,
        )
