"""
AgriSaarthi AI - Image Quality & Leaf Presence Gating (Phase 3).
Validates field leaf photos before AI processing:
- Rejects blurry / out-of-focus images.
- Rejects underexposed (too dark) or overexposed (washed out) images.
- Detects whether plant foliage / leaf tissue is actually present in the frame.
- Provides friendly actionable instructions in the farmer's language.
"""

import io
from typing import Optional, Tuple
from PIL import Image, ImageFilter, ImageStat

from app.core.logging import get_logger
from app.schemas.disease import ImageQualityResult

logger = get_logger(__name__)

QUALITY_MESSAGES = {
    "too_dark": {
        "kn": "ಫೋಟೋ ತುಂಬಾ ಕತ್ತಲೆಯಾಗಿದೆ. ದಯವಿಟ್ಟು ಸ್ಪಷ್ಟ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಅಥವಾ ಕ್ಯಾಮರಾ ಫ್ಲ್ಯಾಶ್ ಆನ್ ಮಾಡಿ ಮತ್ತೊಮ್ಮೆ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
        "hi": "फोटो बहुत अंधेरी है। कृपया स्पष्ट दिन की रोशनी में या कैमरा फ्लैश ऑन करके पुनः फोटो लें।",
        "te": "ఫోటో చాలా చీకటిగా ఉంది. దయచేసి స్పష్టమైన పగటి వెలుతురులో లేదా ఫ్లాష్ ఆన్ చేసి మళ్లీ తీయండి.",
        "en": "The photo is too dark. Please capture the leaf in clear daylight or turn on your camera flash.",
    },
    "overexposed": {
        "kn": "ಫೋಟೋದಲ್ಲಿ ಅತಿಯಾದ ಬೆಳಕು ಬಿದ್ದು ಎಲೆಯ ವಿವರಗಳು ಕಾಣುತ್ತಿಲ್ಲ. ಸೂರ್ಯನ ನೇರ ನೆರಳು ತಪ್ಪಿಸಿ ಸ್ಪಷ್ಟವಾಗಿ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
        "hi": "फोटो में अत्यधिक रोशनी के कारण पत्ते के विवरण नहीं दिख रहे हैं। कृपया छाया में साफ फोटो लें।",
        "te": "ఫోటోలో అధిక వెలుతురు వల్ల ఆకు వివరాలు కనిపించడం లేదు. దయచేసి స్పష్టంగా మళ్లీ తీయండి.",
        "en": "The photo is overexposed or washed out. Please shield the leaf from direct glare and retake.",
    },
    "blurry": {
        "kn": "ಫೋಟೋ ಮಸುಕಾಗಿದೆ (Blurry). ದಯವಿಟ್ಟು ಮೊಬೈಲ್ ಅನ್ನು ಅಲುಗಾಡಿಸದೆ, ರೋಗಬಾಧಿತ ಎಲೆಯ ಮೇಲೆ ಟ್ಯಾಪ್ ಮಾಡಿ (Focus) ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
        "hi": "फोटो धुंधली (Blurry) है। कृपया हाथ स्थिर रखकर पत्ते पर फोकस करके साफ फोटो लें।",
        "te": "ఫోటో అస్పష్టంగా (Blurry) ఉంది. దయచేసి మొబైల్ నిశ్చలంగా ఉంచి ఆకుపై ఫోకస్ చేసి స్పష్టమైన ఫోటో తీయండి.",
        "en": "The photo appears blurry or out of focus. Please hold your phone steady and tap to focus on the leaf.",
    },
    "no_leaf_detected": {
        "kn": "ಚಿತ್ರದಲ್ಲಿ ಯಾವುದೇ ಗಿಡದ ಎಲೆ ಅಥವಾ ಬೆಳೆ ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ರೋಗಲಕ್ಷಣವಿರುವ ಎಲೆಯ ಹತ್ತಿರ ಕ್ಯಾಮರಾ ಹಿಡಿದು ಫೋಟೋ ತೆಗೆಯಿರಿ.",
        "hi": "तस्वीर में कोई पौधे की पत्ती या फसल नहीं पाई गई। कृपया रोगग्रस्त पत्ती के नजदीक से फोटो लें।",
        "te": "చిత్రంలో ఎటువంటి ఆకు లేదా పంట కనిపించలేదు. దయచేసి వ్యాధి సోకిన ఆకు దగ్గరగా ఫోటో తీయండి.",
        "en": "No plant leaf or crop tissue detected in this image. Please capture a close-up photo of the affected plant leaf.",
    },
    "too_small": {
        "kn": "ಫೋಟೋದ ಅಳತೆ ತುಂಬಾ ಚಿಕ್ಕದಾಗಿದೆ. ದಯವಿಟ್ಟು ಕನಿಷ್ಠ 150x150 ಪಿಕ್ಸೆಲ್ ಅಳತೆಯ ಸ್ಪಷ್ಟ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
        "hi": "फोटो का आकार बहुत छोटा है। कृपया उच्च गुणवत्ता वाली फोटो अपलोड करें।",
        "te": "ఫోటో పరిమాణం చాలా చిన్నదిగా ఉంది. దయచేసి స్పష్టమైన ఫోటోను అప్‌లోడ్ చేయండి.",
        "en": "Image resolution is too low. Please upload a clear photo with at least 150x150 resolution.",
    },
    "corrupted": {
        "kn": "ಅಪ್‌ಲೋಡ್ ಮಾಡಲಾದ ಫೈಲ್ ಅಮಾನ್ಯವಾಗಿದೆ ಅಥವಾ ಹಾನಿಗೊಳಗಾಗಿದೆ. ದಯವಿಟ್ಟು ಸರಿಯಾದ JPG ಅಥವಾ PNG ಫೈಲ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
        "hi": "अपलोड की गई फ़ाइल अमान्य या दूषित है। कृपया वैध JPG या PNG फ़ाइल चुनें।",
        "te": "అప్‌లోడ్ చేసిన ఫైల్ చెల్లదు. దయచేసి సరైన JPG లేదా PNG ఫైల్‌ను అప్‌లోడ్ చేయండి.",
        "en": "Uploaded image file is corrupted or unreadable. Please choose a valid JPG or PNG image.",
    },
}


def check_image_quality(image_bytes: bytes, language: str = "kn") -> ImageQualityResult:
    """
    Evaluates photographic quality and checks for presence of plant foliage.
    Returns ImageQualityResult with pass/fail status and farmer-friendly guidance.
    """
    lang = language if language in ["kn", "hi", "te", "en"] else "kn"

    if not image_bytes or len(image_bytes) < 64:
        return ImageQualityResult(
            is_valid=False,
            issue="corrupted",
            guidance=QUALITY_MESSAGES["corrupted"][lang],
        )

    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            img = img.convert("RGB")
            width, height = img.size

            # 1. Size Check
            if width < 64 or height < 64:
                return ImageQualityResult(
                    is_valid=False,
                    issue="too_small",
                    guidance=QUALITY_MESSAGES["too_small"][lang],
                )

            # Resize to standard analysis resolution (160x160) for consistent statistics
            thumb = img.resize((160, 160))
            pixels = list(thumb.getdata())
            total_pixels = len(pixels)

            # 2. Lighting & Exposure Check (Luminance)
            gray = thumb.convert("L")
            stat = ImageStat.Stat(gray)
            mean_luminance = stat.mean[0]

            if mean_luminance < 32.0:
                logger.info(f"Image rejected: too dark (mean luminance = {mean_luminance:.1f})")
                return ImageQualityResult(
                    is_valid=False,
                    issue="too_dark",
                    guidance=QUALITY_MESSAGES["too_dark"][lang],
                )

            if mean_luminance > 238.0:
                logger.info(f"Image rejected: overexposed (mean luminance = {mean_luminance:.1f})")
                return ImageQualityResult(
                    is_valid=False,
                    issue="overexposed",
                    guidance=QUALITY_MESSAGES["overexposed"][lang],
                )

            # 3. Blur Detection via High-Pass Filter Variance
            edges = gray.filter(ImageFilter.FIND_EDGES)
            edge_stat = ImageStat.Stat(edges)
            edge_variance = edge_stat.var[0]

            # High variance in edge filtered image indicates sharp details; very low indicates blur
            if edge_variance < 35.0:
                logger.info(f"Image rejected: blurry (edge variance = {edge_variance:.1f})")
                return ImageQualityResult(
                    is_valid=False,
                    issue="blurry",
                    guidance=QUALITY_MESSAGES["blurry"][lang],
                )

            # 4. Foliage & Plant Tissue Presence
            # Counts green foliage, chlorotic/yellowing leaf tissue, and brown necrotic lesions
            foliage_pixels = 0
            for r, g, b in pixels:
                # Green vegetation: Green channel dominant
                is_green = g > 45 and g > r * 1.05 and g > b * 1.05
                # Chlorotic / yellowing leaf: High R and G, low B
                is_chlorotic = r > 75 and g > 65 and b < 85 and abs(r - g) < 55
                # Diseased brownish necrotic leaf spots
                is_necrotic = r > 70 and g > 50 and b < 70 and r >= g * 0.9
                # Olive / fungal mildew tint
                is_mildew = g > 60 and r > 50 and b < 65

                if is_green or is_chlorotic or is_necrotic or is_mildew:
                    foliage_pixels += 1

            foliage_ratio = foliage_pixels / total_pixels

            if foliage_ratio < 0.08:
                logger.info(f"Image rejected: no plant tissue detected (foliage ratio = {foliage_ratio:.3f})")
                return ImageQualityResult(
                    is_valid=False,
                    issue="no_leaf_detected",
                    guidance=QUALITY_MESSAGES["no_leaf_detected"][lang],
                )

            return ImageQualityResult(
                is_valid=True,
                issue=None,
                guidance=None,
            )

    except Exception as exc:
        logger.warning(f"Image quality pre-validation failed to parse: {exc}")
        return ImageQualityResult(
            is_valid=False,
            issue="corrupted",
            guidance=QUALITY_MESSAGES["corrupted"][lang],
        )
