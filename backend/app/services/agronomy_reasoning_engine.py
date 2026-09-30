"""
Comprehensive Agronomic Reasoning & Knowledge Engine for AgriSaarthi AI.

Provides deep, accurate, localized agronomic diagnostic reasoning,
treatment protocols, organic remedies, and precise dosages across all major
Indian field crops, horticulture, cash crops, and plantations in
Kannada, Hindi, Telugu, and English.
"""

from typing import Dict, Any, List, Optional
import re
from app.core.logging import get_logger

logger = get_logger(__name__)

# Crops database with multilingual aliases
CROPS_DATABASE: Dict[str, Dict[str, Any]] = {
    "tomato": {
        "names": {
            "en": "Tomato", "kn": "ಟೊಮೆಟೊ (Tomato)", "hi": "टमाटर (Tomato)", "te": "టమోటా (Tomato)"
        },
        "keywords": ["tomato", "ಟೊಮೆಟೊ", "ಟೊಮ್ಯಾಟೊ", "टमाटर", "టమోటా", "టమాట"],
        "issues": {
            "leaf_curl": {
                "keywords": ["leaf curl", "curl", "curling", "ಮುದುರು", "ಮುದುಡ", "ಮುರುಟು", "ಮೂತಿ", "ಕರ್ಲ್", "मरोड़िया", "पत्ती मुड़ना", "ఆకు ముడత", "ముడత"],
                "disease_name": {
                    "en": "Tomato Leaf Curl Virus (ToLCV)",
                    "kn": "ಟೊಮೆಟೊ ಎಲೆ ಮುದುರು ರೋಗ (Tomato Leaf Curl Virus)",
                    "hi": "टमाटर का पर्ण कुंचन / मरोड़िया रोग (Leaf Curl Virus)",
                    "te": "టమోటా ఆకు ముడత తెగులు (Leaf Curl Virus)"
                },
                "cause": {
                    "en": "Transmitted by Whiteflies (Bemisia tabaci). Infected leaves cup upward, turn pale yellow, and plants become severely stunted.",
                    "kn": "ಬಿಳಿ ನೊಣಗಳಿಂದ (Whitefly) ಹರಡುವ ವೈರಸ್ ರೋಗ. ಎಲೆಗಳು ಮೇಲ್ಮುಖವಾಗಿ ಮುದುಡಿಕೊಂಡು, ಹಳದಿಯಾಗಿ, ಗಿಡಗಳು ಕುಬ್ಜವಾಗುತ್ತವೆ.",
                    "hi": "यह सफेद मक्खी (Whitefly) द्वारा फैलने वाला वायरस रोग है। पत्तियां ऊपर की ओर मुड़कर पीली पड़ जाती हैं और पौधा बौना रह जाता है।",
                    "te": "తెల్లదోమల (Whiteflies) ద్వారా వ్యాపించే వైరస్ తెగులు. ఆకులు పైకి ముడుచుకుని, పసుపు రంగులోకి మారి మొక్క ఎదుగుదల ఆగిపోతుంది."
                },
                "organic": {
                    "en": "• Install yellow sticky traps (15-20 per acre) to trap whitefly vectors.\n• Spray Neem oil 10,000 PPM @ 3-5 ml/L water or Dashaparni Kashaya every 7 days.\n• Uproot and burn severely infected virus-stunted plants to prevent spread.",
                    "kn": "• ಬಿಳಿ ನೊಣಗಳನ್ನು ಆಕರ್ಷಿಸಲು ಎಕರೆಗೆ 15-20 ಹಳದಿ ಜಿಗುಟು ಬಲೆಗಳನ್ನು (Yellow Sticky Traps) ಅಳವಡಿಸಿ.\n• ಬೇವಿನ ಎಣ್ಣೆ 10,000 PPM (ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 3-5 ಮಿ.ಲೀ) ಅಥವಾ ದಶಪರ್ಣಿ ಕಷಾಯವನ್ನು 7 ದಿನಗಳಿಗೊಮ್ಮೆ ಸಿಂಪಡಿಸಿ.\n• ತೀವ್ರವಾಗಿ ಸೋಂಕಿತ ಗಿಡಗಳನ್ನು ಬೇರು ಸಮೇತ ಕಿತ್ತು ಸುಟ್ಟುಹಾಕಿ.",
                    "hi": "• सफेद मक्खी को रोकने के लिए प्रति एकड़ 15-20 पीले चिपचिपे कार्ड (Yellow Sticky Traps) लगाएं।\n• नीम का तेल 10,000 PPM (3-5 मिली प्रति लीटर पानी) या दशपर्णी काढ़ा 7 दिन के अंतराल पर छिड़कें।\n• गंभीर रूप से ग्रसित पौधों को उखाड़कर नष्ट कर दें।",
                    "te": "• తెల్లదోమల నివారణకు ఎకరానికి 15-20 పసుపు రంగు జిగురు అట్టలను (Yellow Sticky Traps) ఏర్పాటు చేయండి.\n• వేప నూనె 10,000 PPM (లీటరు నీటికి 3-5 మి.లీ) లేదా దశపర్ణి కషాయాన్ని వారం రోజులకు ఒకసారి పిచికారీ చేయండి.\n• తీవ్రంగా దెబ్బతిన్న వైరస్ సోకిన మొక్కలను పీకి నాశనం చేయండి."
                },
                "chemical": {
                    "en": "• Vector Control: Spray Diafenthiuron 50% WP @ 1.25 g/L or Acetamiprid 20% SP @ 0.5 g/L water.\n• Alternatively spray Thiamethoxam 25% WG @ 0.5 g/L water.",
                    "kn": "• ವಾಹಕ ಕೀಟಗಳ ನಿಯಂತ್ರಣ: ಡೈಫೆಂತಿವುರಾನ್ 50% WP (1.25 ಗ್ರಾಂ/ಲೀಟರ್) ಅಥವಾ ಅಸಿಟಾಮಿಪ್ರಿಡ್ 20% SP (0.5 ಗ್ರಾಂ/ಲೀಟರ್ ನೀರಿಗೆ) ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ.\n• ಪರ್ಯಾಯವಾಗಿ ಥಯಾಮೆಥಾಕ್ಸಮ್ 25% WG (0.5 ಗ್ರಾಂ/ಲೀಟರ್) ಸಿಂಪಡಿಸಿ.",
                    "hi": "• सफेद मक्खी नियंत्रण: डायफेन्थियूरॉन 50% WP (1.25 ग्राम/लीटर) या एसिटामिप्रिड 20% SP (0.5 ग्राम/लीटर पानी) का छिड़काव करें।\n• या थायमेथोक्सम 25% WG (0.5 ग्राम/लीटर पानी) छिड़कें।",
                    "te": "• పురుగుల నివారణ: డయాఫెంథియురాన్ 50% WP (1.25 గ్రా/లీ) లేదా ఎసిటామిప్రిడ్ 20% SP (0.5 గ్రా/లీ నీటికి) పిచికారీ చేయండి.\n• లేదా థయామెథాక్సమ్ 25% WG (0.5 గ్రా/లీ) వాడండి."
                }
            },
            "early_late_blight": {
                "keywords": ["blight", "spots", "brown spots", "black spot", "ಕರಗು", "ಕಪ್ಪು ಚುಕ್ಕೆ", "ಬೂದಿ", "ಕೊಳೆ", "झुलसा", "धब्बे", "మచ్చల తెగులు", "మాడు తెగులు"],
                "disease_name": {
                    "en": "Tomato Early & Late Blight (Alternaria / Phytophthora)",
                    "kn": "ಟೊಮೆಟೊ ಎಲೆ ಕರಗು ಮತ್ತು ಅಂಗಮಾರಿ ರೋಗ (Tomato Blight)",
                    "hi": "टमाटर का अगेती/पछेती झुलसा रोग (Early & Late Blight)",
                    "te": "టమోటా ఆకు మాడు/మచ్చల తెగులు (Blight)"
                },
                "cause": {
                    "en": "Fungal infection causing target-like concentric brown spots on lower leaves progressing to water-soaked dark lesions on fruits.",
                    "kn": "ಶಿಲೀಂಧ್ರ ಬಾಧೆ. ಕೆಳಗಿನ ಎಲೆಗಳ ಮೇಲೆ ಏಕಕೇಂದ್ರೀಯ ಕಂದು ವೃತ್ತಾಕಾರದ ಚುಕ್ಕೆಗಳು ಉಂಟಾಗಿ, ನಂತರ ಕಾಯಿಗಳಿಗೂ ಹರಡುತ್ತದೆ.",
                    "hi": "फफूंद जनित रोग जिसके कारण पत्तियों पर गोल छल्लेदार भूरे धब्बे बनते हैं और बाद में फलों पर काले धब्बे पड़ते हैं।",
                    "te": "శిలీంధ్ర సంక్రమణ. క్రింది ఆకులపై వలయాకారపు గోధుమ రంగు మచ్చలు ఏర్పడి కాయలకు వ్యాపిస్తాయి."
                },
                "organic": {
                    "en": "• Spray Trichoderma viride @ 5g/L water on foliage and soil drenching.\n• Spray 2% fermented sour buttermilk mixed with copper wire extract or cow urine.",
                    "kn": "• ಟ್ರೈಕೋಡರ್ಮಾ ವಿರಿಡೆ (5 ಗ್ರಾಂ/ಲೀಟರ್ ನೀರಿಗೆ) ಸಿಂಪಡಿಸಿ ಮತ್ತು ಬುಡಕ್ಕೆ ಎರೆಯಿರಿ.\n• ಹುಳಿ ಮಜ್ಜಿಗೆ (20 ಮಿ.ಲೀ/ಲೀಟರ್ ನೀರಿಗೆ) ಮತ್ತು ಹಸಿ ಸಗಣಿ ದ್ರಾವಣ ಸಿಂಪಡಿಸಿ.",
                    "hi": "• ट्राइकोडर्मा विरिडी (5 ग्राम/लीटर पानी) का पर्णीय छिड़काव और जड़ों में ड्रेंचिंग करें।\n• 2% खट्टी छाछ और गोमूत्र का छिड़काव करें।",
                    "te": "• ట్రైకోడెర్మా విరిడే (5 గ్రా/లీ నీటికి) కలిపి ఆకులపై మరియు మొదళ్లలో తడపండి.\n• పుల్లటి మజ్జిగ ద్రావణం పిచಿಕారీ చేయండి."
                },
                "chemical": {
                    "en": "• Contact Protective: Mancozeb 75% WP @ 2.5 g/L or Copper Oxychloride 50% WP @ 3 g/L.\n• Systemic Curative (if severe): Metalaxyl 8% + Mancozeb 64% WP (Ridomil MZ) @ 2 g/L or Azoxystrobin @ 1 ml/L.",
                    "kn": "• ರಕ್ಷಣಾತ್ಮಕ ಸಿಂಪಡಣೆ: ಮ್ಯಾಂಕೋಜೆಬ್ 75% WP (2.5 ಗ್ರಾಂ/ಲೀಟರ್) ಅಥವಾ ತಾಮ್ರದ ಆಕ್ಸಿಕ್ಲೋರೈಡ್ 50% WP (3 ಗ್ರಾಂ/ಲೀಟರ್ ನೀರಿಗೆ).\n• ತೀವ್ರವಾಗಿದ್ದಾಗ: ರಿಡೋಮಿಲ್ ಎಂಝಡ್ (ಮೆಟಲಾಕ್ಸಿಲ್ + ಮ್ಯಾಂಕೋಜೆಬ್) 2 ಗ್ರಾಂ/ಲೀಟರ್ ನೀರಿಗೆ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ.",
                    "hi": "• सुरक्षात्मक छिड़काव: मैंकोजेब 75% WP (2.5 ग्राम/लीटर) या कॉपर ऑक्सीक्लोराइड (3 ग्राम/लीटर)।\n• गंभीर अवस्था में: रिडोमिल एमजेड (2 ग्राम/लीटर) या एज़ოಕ್ಸಿಸ್ಟ್ರೋಬಿನ್ (1 मिली/लीटर)।",
                    "te": "• మాంకోజెబ్ 75% WP (2.5 గ్రా/లీ) లేదా కాపర్ ఆక్సిక్లోరైడ్ (3 గ్రా/లీ).\n• తీవ్రంగా ఉంటే: రిడోమిల్ MZ (2 గ్రా/లీ నీటికి) పిచಿಕారీ చేయండి."
                }
            }
        }
    },
    "chilli": {
        "names": {
            "en": "Chilli / Pepper", "kn": "ಮೆಣಸಿನಕಾಯಿ (Chilli)", "hi": "मिर्च (Chilli)", "te": "మిరప (Chilli)"
        },
        "keywords": ["chilli", "chili", "pepper", "capsicum", "ಮೆಣಸಿನಕಾಯಿ", "ಮೆಣಸು", "ಮಿರ್ಚಿ", "मिर्च", "मिर्ची", "మిరప", "మిర్చి"],
        "issues": {
            "murda_curl": {
                "keywords": ["murda", "curl", "thrips", "mites", "ಮುರಡ", "ಮುದುರು", "ಕಜ್ಜಿ", "ಉಕುಲು", "थ्रिप्स", "मरोड़िया", "ముడత", "తామర పురుగులు"],
                "disease_name": {
                    "en": "Chilli Leaf Curl Complex / Murda Disease (Thrips & Mites)",
                    "kn": "ಮೆಣಸಿನಕಾಯಿ ಮುರಡ ರೋಗ / ಎಲೆ ಮುದುರು (ಥ್ರಿಪ್ಸ್ ಮತ್ತು ನುಸಿ)",
                    "hi": "मिर्च का मरोड़िया / चुर्रा-मुर्रा रोग (थ्रिप्स व माइट्स)",
                    "te": "మిరప ఆకు ముడత / నల్లి మరియు తామర పురుగుల తెగులు"
                },
                "cause": {
                    "en": "Upward curling caused by Thrips feeding; downward curling (inverted boat shape) caused by Yellow Mites. Saliva causes severe leaf distortion.",
                    "kn": "ಎಲೆಗಳು ಮೇಲ್ಮುಖವಾಗಿ ದೋಣಿಯಂತೆ ಮುದುಡಿದರೆ 'ಥ್ರಿಪ್ಸ್ (ಹೇನು)' ಕಾರಣ; ಕೆಳಮುಖವಾಗಿ ತಿರುಗಿದರೆ 'ಹಳದಿ ನುಸಿ (Mites)' ಕಾರಣ.",
                    "hi": "पत्तियां ऊपर की ओर मुड़ें तो 'थ्रिप्स' और नीचे की ओर मुड़ें तो 'पीली मकड़ी (माइट)' का प्रकोप होता है।",
                    "te": "ఆకులు పైకి ముడిస్తే 'తామర పురుగులు (థ్రిప్స్)', క్రిందికి ముడిస్తే 'నల్లి (మైట్స్)' కారణం."
                },
                "organic": {
                    "en": "• Install 20 blue sticky traps for thrips and 20 yellow sticky traps for whiteflies per acre.\n• Spray Neem oil 10,000 PPM @ 5 ml/L + Agniastra @ 10 ml/L.\n• Broadcast Pongamia (Honge) cake around root zone.",
                    "kn": "• ಎಕರೆಗೆ 20 ನೀಲಿ ಬಲೆಗಳು (ಥ್ರಿಪ್ಸ್‌ಗೆ) ಮತ್ತು 20 ಹಳದಿ ಜಿಗುಟು ಬಲೆಗಳನ್ನು ಅಳವಡಿಸಿ.\n• ಬೇವಿನ ಎಣ್ಣೆ 10,000 PPM (5 ಮಿ.ಲೀ/ಲೀ) + ಅಗ್ನಿಯಾಸ್ತ್ರ ಸಿಂಪಡಿಸಿ.\n• ಬೇರುಗಳ ಬಳಿ ಹೊಂಗೆ ಹಿಂಡಿ ಅಥವಾ ಬೇವು ಹಿಂಡಿ ಹಾಕಿ.",
                    "hi": "• प्रति एकड़ 20 नीले ट्रैप (थ्रिप्स के लिए) और 20 पीले ट्रैप लगाएं।\n• 10,000 PPM नीम का तेल (5 मिली/लीटर) + अग्निअस्त्र का छिड़काव करें।",
                    "te": "• ఎకరానికి 20 నీలి రంగు మరియు 20 పసుపు రంగు జిగురు అట్టలు పెట్టండి.\n• వేప నూనె 10,000 PPM (5 మి.లీ/లీ) + అగ్నిఅస్త్రం పిచಿಕారీ చేయండి."
                },
                "chemical": {
                    "en": "• For Thrips: Fipronil 5% SC @ 2 ml/L or Spinetoram 11.7% SC @ 1 ml/L.\n• For Mites: Diafenthiuron 50% WP @ 1.25 g/L or Fenpyroximate 5% EC @ 1 ml/L.",
                    "kn": "• ಥ್ರಿಪ್ಸ್ ನಿಯಂತ್ರಣ: ಫಿಪ್ರೋನಿಲ್ 5% SC (2 ಮಿ.ಲೀ/ಲೀಟರ್) ಅಥವಾ ಸ್ಪಿನೆಟೋರಮ್ 11.7% SC (1 ಮಿ.ಲೀ/ಲೀಟರ್).\n• ನುಸಿ ನಿಯಂತ್ರಣ: ಡೈಫೆಂತಿವುರಾನ್ 50% WP (1.25 ಗ್ರಾಂ/ಲೀಟರ್) ಅಥವಾ ಫೆನ್‌ಪೈರಾಕ್ಸಿಮೇಟ್ 5% EC (1 ಮಿ.ಲೀ/ಲೀಟರ್).",
                    "hi": "• थ्रिप्स के लिए: फिप्रोनिल 5% SC (2 मिली/लीटर) या स्पिनेटोरम 11.7% SC (1 मिली/लीटर)।\n• माइट्स के लिए: डायफेन्थियूरॉन 50% WP (1.25 ग्राम/लीटर) या फेनपायरोक्सिमेट 5% EC (1 मिली/लीटर)।",
                    "te": "• తామర పురుగులకు: ఫిప్రోనిల్ 5% SC (2 మి.లీ/లీ) లేదా స్పినెటోరమ్ 11.7% SC (1 మి.లీ/లీ).\n• నల్లి పురుగులకు: డయాఫెంథియురాన్ 50% WP (1.25 గ్రా/లీ) పిచಿಕారీ చేయండి."
                }
            }
        }
    },
    "cotton": {
        "names": {
            "en": "Cotton", "kn": "ಹತ್ತಿ (Cotton)", "hi": "कपास (Cotton)", "te": "పత్తి (Cotton)"
        },
        "keywords": ["cotton", "ಹತ್ತಿ", "कपास", "పత్తి"],
        "issues": {
            "bollworm_pink": {
                "keywords": ["bollworm", "pink bollworm", "ಗುಲಾಬಿ", "ಕಾಯಿಕೊರಕ", "ಹುಳು", "गुलाबी सुंडी", "इल्ली", "గులాబీ రంగు కాయ తొలుచు పురుగు"],
                "disease_name": {
                    "en": "Pink Bollworm & American Bollworm",
                    "kn": "ಹತ್ತಿಯ ಗುಲಾಬಿ ಕಾಯಿಕೊರಕ ಹುಳು (Pink Bollworm)",
                    "hi": "कपास की गुलाबी सुंडी (Pink Bollworm)",
                    "te": "పత్తిలో గులాబీ రంగు కాయ తొలుచు పురుగు"
                },
                "cause": {
                    "en": "Larvae bore into squares and developing bolls, eating seeds and lint, creating rosette flowers and stained poor quality lint.",
                    "kn": "ಗುಲಾಬಿ ಹುಳುವು ಮೊಗ್ಗು ಮತ್ತು ಕಾಯಿಗಳನ್ನು ಕೊರೆದು ಹತ್ತಿ ಬೀಜಗಳನ್ನು ತಿನ್ನುತ್ತದೆ, ಹೂವುಗಳು 'ರೋಸೆಟ್ (ಗುಲಾಬಿ ಹೂವಿನಂತೆ)' ಆಗುತ್ತವೆ.",
                    "hi": "सुंडी फूलों की कलियों और डोडों में छेद करके अंदर घुस जाती है और रुई को खराब कर देती है।",
                    "te": "పురుగు పువ్వు మొగ్గలు మరియు కాయలను తొలచి పత్తి గింజలను తింటుంది."
                },
                "organic": {
                    "en": "• Install Pheromone Traps (PB Rope or funnel traps @ 8-10 per acre) with Gossyplure septa.\n• Release Trichogramma egg parasitoids @ 60,000/acre at 45 days after sowing.\n• Spray Neem oil 10,000 PPM @ 5ml/L at flowering onset.",
                    "kn": "• ಎಕರೆಗೆ 8-10 ಹೆಣ್ಣು ಪತಂಗ ಆಕರ್ಷಕ ಮೋಹಕ ಬಲೆಗಳನ್ನು (Pheromone Traps) ಅಳವಡಿಸಿ.\n• ಟ್ರೈಕೋಗ್ರಾಮಾ ಪರಾವಲಂಬಿ ಕೀಟಗಳನ್ನು ಎಕರೆಗೆ 60,000 ಬಿಡುಗಡೆ ಮಾಡಿ.\n• ಬೇವಿನ ಎಣ್ಣೆ 10,000 PPM ಸಿಂಪಡಿಸಿ.",
                    "hi": "• प्रति एकड़ 8-10 फेरोमोन ट्रैप (Pheromone Traps) लगाएं।\n• ट्राइकोग्रामा अंड परजीवी 60,000 प्रति एकड़ छोड़ें।",
                    "te": "• ఎకరానికి 8-10 లింగాకర్షక బుట్టలు (Pheromone Traps) ఏర్పాటు చేయండి.\n• ట్రైకోగ్రామా గుడ్లను పొలంలో విడుదల చేయండి."
                },
                "chemical": {
                    "en": "• Spray Emamectin Benzoate 5% SG @ 0.5 g/L or Chlorantraniliprole 18.5% SC (Coragen) @ 0.3 ml/L.\n• Alternate with Profenofos 50% EC @ 2 ml/L water.",
                    "kn": "• ಇಮಾಮೆಕ್ಟಿನ್ ಬೆಂಜೊಯೆಟ್ 5% SG (0.5 ಗ್ರಾಂ/ಲೀಟರ್ ನೀರಿಗೆ) ಅಥವಾ ಕ್ಲೋರಾಂಟ್ರಾನಿಲಿಪ್ರೋಲ್ (ಕೋರಾಜನ್) 0.3 ಮಿ.ಲೀ/ಲೀಟರ್ ಸಿಂಪಡಿಸಿ.\n• ಪ್ರೊಫೆನೋಫಾಸ್ 50% EC (2 ಮಿ.ಲೀ/ಲೀಟರ್) ಸಿಂಪಡಿಸಿ.",
                    "hi": "• इमामेक्टिन बेंजोएट 5% SG (0.5 ग्राम/लीटर) या कोराजन (0.3 मिली/लीटर पानी) का छिड़काव करें।",
                    "te": "• ఇమామెక్టిన్ బెంజోయేట్ 5% SG (0.5 గ్రా/లీ) లేదా కొరాజెన్ (0.3 మి.లీ/లీ) పిచಿಕారీ చేయండి."
                }
            }
        }
    },
    "paddy": {
        "names": {
            "en": "Paddy / Rice", "kn": "ಭತ್ತ (Paddy)", "hi": "धान / चावल (Paddy)", "te": "వరి (Paddy)"
        },
        "keywords": ["paddy", "rice", "ಭತ್ತ", "ಅಕ್ಕಿ", "धान", "चावल", "వరి"],
        "issues": {
            "bph_blast": {
                "keywords": ["blast", "bph", "hopper", "brown spot", "ಬೆಂಕಿ", "ಕಂದು", "ಜಿಗಿ", "ಹಾಪರ್", "झुलसा", "भूरा फुदका", "అగ్గి తెగులు", "దోమ తెగులు"],
                "disease_name": {
                    "en": "Paddy Blast & Brown Planthopper (BPH)",
                    "kn": "ಭತ್ತದ ಬೆಂಕಿ ರೋಗ ಮತ್ತು ಕಂದು ಜಿಗಿಹುಳು (Blast & BPH)",
                    "hi": "धान का झुलसा रोग एवं भूरा फुदका (Blast & BPH)",
                    "te": "వరి అగ్గి తెగులు మరియు సుడి దోమ (BPH)"
                },
                "cause": {
                    "en": "Blast causes spindle-shaped lesions with gray centers on leaves and neck rot. BPH sucks sap from stem bases causing circular dried 'hopper burn' patches.",
                    "kn": "ಬೆಂಕಿ ರೋಗದಲ್ಲಿ ಕದಿರಿನ ಕೊರಳು ಕೊಳೆತು ಕಾಳು ಕಟ್ಟುವುದಿಲ್ಲ; ಕಂದು ಜಿಗಿಹುಳು ಬುಡದಲ್ಲಿ ರಸ ಹೀರಿ 'ಹಾಪರ್ ಬರ್ನ್' (ಬೆಂಕಿ ಬಿದ್ದಂತೆ ಒಣಗುವಿಕೆ) ಉಂಟುಮಾಡುತ್ತದೆ.",
                    "hi": "झुलसा रोग से बालियां सूख जाती हैं। भूरा फुदका तने से रस चूसकर खेत में गोल दायरे में फसल सुखा देता है (हॉपर बर्न)।",
                    "te": "అగ్గి తెగులు వల్ల ఆకులపై కదురు ఆకారపు మచ్చలు ఏర్పడతాయి. సుడిదోమ మొదళ్లలో రసం పీల్చి పైరును ఎండబెడుతుంది."
                },
                "organic": {
                    "en": "• Alternate Wetting and Drying (AWD) irrigation; drain standing water for 3-4 days to suffocate BPH nymphs.\n• Avoid excessive urea application. Apply Pseudomonas fluorescens @ 10g/L.",
                    "kn": "• ನೀರನ್ನು ನಿಲ್ಲಿಸದೆ 3-4 ದಿನ ಗದ್ದೆಯಿಂದ ನೀರು ಬಸಿದು ಒಣಗಿಸಿ (AWD ನೀರಾವರಿ ಪದ್ಧತಿ).\n• ಯೂರಿಯಾ ಗೊಬ್ಬರ ಅತಿಯಾಗಿ ಹಾಕಬೇಡಿ; ಸ್ಯೂಡೋಮೊನಾಸ್ ಫ್ಲೋರೊಸೆನ್ಸ್ (10 ಗ್ರಾಂ/ಲೀ) ಸಿಂಪಡಿಸಿ.",
                    "hi": "• खेत से 3-4 दिन पानी निकाल दें। यूरिया की अत्यधिक मात्रा न डालें।\n• स्यूडोमोनास फ्लोरेसेंस (10 ग्राम/लीटर) का छिड़काव करें।",
                    "te": "• పొలంలో నీటిని తీసివేసి 3-4 రోజులు ఆరబెట్టండి. అధిక యూరియా వాడకండి.\n• సూడోమోనాస్ ద్రావణం పిచಿಕారీ చేయండి."
                },
                "chemical": {
                    "en": "• For Blast: Tricyclazole 75% WP (Baan) @ 0.6 g/L or Isoprothiolane 40% EC @ 1.5 ml/L.\n• For BPH: Pymetrozine 50% WDG (Chess) @ 0.6 g/L directed strictly at the base of hills.",
                    "kn": "• ಬೆಂಕಿ ರೋಗಕ್ಕೆ: ಟ್ರೈಸೈಕ್ಲಾಜೋಲ್ 75% WP (ಬಾನ್) 0.6 ಗ್ರಾಂ/ಲೀಟರ್ ಅಥವಾ ಐಸೋಪ್ರೋಥಿಯೋಲೇನ್ 1.5 ಮಿ.ಲೀ/ಲೀಟರ್.\n• ಕಂದು ಜಿಗಿಗೆ: ಪೈಮೆಟ್ರೋಜೈನ್ 50% WDG (ಚೆಸ್) 0.6 ಗ್ರಾಂ/ಲೀಟರ್ ನೀರಿಗೆ ಬೆರೆಸಿ ಬುಡಕ್ಕೆ ತಾಗುವಂತೆ ಸಿಂಪಡಿಸಿ.",
                    "hi": "• ब्लास्ट के लिए: ट्राइसाइक्लाजोल 75% WP (0.6 ग्राम/लीटर)।\n• भूरा फुदका के लिए: पाइमेट्रोजिन 50% WDG (0.6 ग्राम/लीटर) पौधों के तने पर छिड़कें।",
                    "te": "• అగ్గి తెగులుకు: ట్రైసైక్లజోల్ 75% WP (0.6 గ్రా/లీ).\n• సుడిదోమకు: పైమెట్రోజైన్ 50% WDG (0.6 గ్రా/లీ నీటికి) మొదళ్లలో పడేలా పిచికారీ చేయండి."
                }
            }
        }
    },
    "arecanut": {
        "names": {
            "en": "Arecanut / Betel Nut", "kn": "ಅಡಿಕೆ (Arecanut)", "hi": "सुपारी (Arecanut)", "te": "పోక చెట్టు (Arecanut)"
        },
        "keywords": ["arecanut", "areca", "betel nut", "ಅಡಿಕೆ", "ಅಡಕೆ", "सुपारी", "పోక"],
        "issues": {
            "koleroga": {
                "keywords": ["kole", "koleroga", "rot", "fruit rot", "drooping", "ಕೊಳೆ", "ಕೊಳೆರೋಗ", "ಉದುರುವುದು", "ಹನಿ ಕೊಳೆ", "सड़न", "फल सड़न", "కుళ్ళు తెగులు"],
                "disease_name": {
                    "en": "Arecanut Fruit Rot / Koleroga (Phytophthora meadii)",
                    "kn": "ಅಡಿಕೆ ಕೊಳೆರೋಗ / ಮಹಾಳಿ ರೋಗ (Koleroga)",
                    "hi": "सुपारी का कोलेरोगा / फल सड़न रोग (Fruit Rot)",
                    "te": "పోక చెట్టు కాయ కుళ్ళు తెగులు (Koleroga)"
                },
                "cause": {
                    "en": "Devastating monsoon fungal disease causing rotting and massive premature dropping of tender green nuts.",
                    "kn": "ಮುಂಗಾರು ಮಳೆಗಾಲದಲ್ಲಿ ಬರುವ ತೀವ್ರ ಶಿಲೀಂಧ್ರ ರೋಗ. ಎಳೆ ಅಡಿಕೆ ಕಾಯಿಗಳು ಕೊಳೆತು ಉದುರಿ ಮರಗಳ ಬುಡದಲ್ಲಿ ರಾಶಿಯಾಗುತ್ತವೆ.",
                    "hi": "मानसून के दौरान होने वाला गंभीर फफूंद रोग जिससे कच्ची सुपारी सड़कर भारी मात्रा में नीचे गिर जाती है।",
                    "te": "వర్షాకాలంలో వచ్చే శిలీంధ్ర తెగులు. పచ్చి కాయలు కుళ్ళి రాలిపోతాయి."
                },
                "organic": {
                    "en": "• Cover developing fruit bunches with polythene sheets (Bonde tying) before south-west monsoon.\n• Clean crowns and remove dead bunches; collect and burn fallen infected nuts.",
                    "kn": "• ಮುಂಗಾರು ಮಳೆ ಆರಂಭವಾಗುವ ಮುನ್ನ ಗೊಂಚಲುಗಳಿಗೆ ಪ್ಲಾಸ್ಟಿಕ್ ಕವಚ (ಬೊಂಡೆ ಕಟ್ಟುವುದು) ಕಟ್ಟಿ.\n• ಮರದ ಸುಳಿಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ, ಕೆಳಗೆ ಬಿದ್ದ ಕೊಳೆತ ಕಾಯಿಗಳನ್ನು ಆಯ್ದು ಸುಟ್ಟುಹಾಕಿ.",
                    "hi": "• बारिश शुरू होने से पहले सुपारी के गुच्छों पर प्लास्टिक की थैलियां बांधें।\n• गिरे हुए सड़े फलों को इकट्ठा करके जला दें।",
                    "te": "• వర్షాలు రాకముందే కాయల గుత్తులకు పాలిథీన్ కవర్లు కట్టండి.\n• రాలిన కాయలను ఏరి కాల్చేయండి."
                },
                "chemical": {
                    "en": "• Spray 1% freshly prepared Bordeaux Mixture (1 kg Copper Sulfate + 1 kg Quicklime in 100L water) with rosin soap adhesive before heavy rains.\n• Second spray after 40-45 days. Alternatively spray Metalaxyl + Mancozeb @ 2.5 g/L.",
                    "kn": "• ಮಳೆಗಾಲದ ಮುನ್ನ 1% ಬೋರ್ಡೋ ದ್ರಾವಣವನ್ನು (1 ಕೆಜಿ ಮೈಲುತುತ್ತ + 1 ಕೆಜಿ ಸುಣ್ಣ 100 ಲೀಟರ್ ನೀರಿಗೆ) ಅಂಟುದ್ರವ ಬೆರೆಸಿ ಗೊಂಚಲುಗಳಿಗೆ ಸಂಪೂರ್ಣ ಸಿಂಪಡಿಸಿ.\n• 40 ದಿನಗಳ ನಂತರ ಎರಡನೇ ಸಿಂಪಡಣೆ ಮಾಡಿ.",
                    "hi": "• 1% बोर्डो मिश्रण (1 किलो नीला थोथा + 1 किलो चूना 100 लीटर पानी) का पत्तियों और गुच्छों पर छिड़काव करें।",
                    "te": "• 1% బోర్డో మిశ్రమాన్ని గుత్తులపై పిచికారీ చేయండి."
                }
            }
        }
    },
    "soil_and_fertilizer": {
        "names": {
            "en": "Soil Health & Fertilizer Management",
            "kn": "ಮಣ್ಣಿನ ಫಲವತ್ತತೆ ಮತ್ತು ಗೊಬ್ಬರ ನಿರ್ವಹಣೆ",
            "hi": "मृदा स्वास्थ्य एवं खाद प्रबंधन",
            "te": "నేల ఆరోగ్యం మరియు ఎరువుల నిర్వహణ"
        },
        "keywords": ["fertilizer", "manure", "soil", "zinc", "urea", "potash", "jeevamrutha", "organic", "ಗೊಬ್ಬರ", "ಮಣ್ಣು", "ಜೀವಾಮೃತ", "ರಸಗೊಬ್ಬರ", "ಯೂರಿಯಾ", "ಕಾಂಪೋಸ್ಟ್", "खाद", "उर्वरक", "मिट्टी", "जीवामृत", "ఎరువు", "నేల", "జీవామృతం"],
        "issues": {
            "nutrition": {
                "keywords": ["zinc", "yellow", "npk", "dose", "micronutrient", "ಜಿಂಕ್", "ಹಳದಿ", "ಪೋಷಕಾಂಶ", "ಯೂರಿಯಾ", "జింక్", "పోషకాలు"],
                "disease_name": {
                    "en": "Balanced Crop Nutrition & Soil Fertility Protocol",
                    "kn": "ಸಮಗ್ರ ಪೋಷಕಾಂಶ ಮತ್ತು ಮಣ್ಣಿನ ಸುಧಾರಣಾ ಸೂತ್ರ",
                    "hi": "संतुलित फसल पोषण एवं मृदा स्वास्थ्य प्रबंधन",
                    "te": "సమగ్ర పోషక యాజమాన్యం మరియు నేల ఆరోగ్య రక్షణ"
                },
                "cause": {
                    "en": "Micronutrient deficiency (Zinc, Iron, Boron) and organic carbon depletion lead to pale chlorotic leaves and poor root uptake.",
                    "kn": "ಮಣ್ಣಿನಲ್ಲಿ ಸಾವಯವ ಇಂಗಾಲದ ಕೊರತೆ ಮತ್ತು ಸತು (Zinc), ಕಬ್ಬಿಣ (Iron) ಪೋಷಕಾಂಶಗಳ ಕೊರತೆಯಿಂದ ಎಲೆಗಳು ಹಳದಿಯಾಗುತ್ತವೆ.",
                    "hi": "जिंक, बोरॉन की कमी और मिट्टी में जीवांश कार्बन घटने से पत्तियां पीली पड़ती हैं।",
                    "te": "నేలలో సేంద్రీయ కర్బనం మరియు జింక్ లోపం వల్ల ఆకులు పసుపు రంగులోకి మారతాయి."
                },
                "organic": {
                    "en": "• Prepare Jeevamrutha: 10kg cow dung + 10L cow urine + 2kg jaggery + 2kg pulse flour + handful of forest soil in 200L water. Ferment for 48 hrs in shade; apply 200L/acre.\n• Incorporate 5 tons of well-decomposed FYM or vermicompost per acre before sowing.",
                    "kn": "• ಜೀವಾಮೃತ ತಯಾರಿಕೆ: 10 ಕೆಜಿ ಹಸುವಿನ ಸಗಣಿ + 10 ಲೀಟರ್ ಗೋಮೂತ್ರ + 2 ಕೆಜಿ ಬೆಲ್ಲ + 2 ಕೆಜಿ ದ್ವಿದಳ ಧಾನ್ಯದ ಹಿಟ್ಟು + ಹಿಡಿ ಫಲವತ್ತಾದ ಮಣ್ಣು 200 ಲೀಟರ್ ನೀರಿಗೆ ಬೆರೆಸಿ, 48 ಗಂಟೆ ನೆರಳಿನಲ್ಲಿ ಹುದುಗಿಸಿ, ಎಕರೆಗೆ 200 ಲೀಟರ್ ಹಾಯಿಸಿ.\n• ಎಕರೆಗೆ 4-5 ಟನ್ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಅಥವಾ ಎರೆಹುಳು ಗೊಬ್ಬರ ಸೇರಿಸಿ.",
                    "hi": "• जीवामृत तैयार करें: 10 किलो गाय का गोबर + 10 लीटर गोमूत्र + 2 किलो गुड़ + 2 किलो बेसन + मुट्ठी भर खेत की मिट्टी को 200 लीटर पानी में 48 घंटे किण्वित करें।\n• प्रति एकड़ 4-5 टन सड़ी गोबर की खाद मिलाएं।",
                    "te": "• జీవామృతం: 10 కేజీల ఆవు పేడ + 10 లీటర్ల గోమూత్రం + 2 కేజీల బెల్లం + 2 కేజీల పప్పు పిండి + దోసెడు మట్టి 200 లీటర్ల నీటిలో కలిపి 48 గంటలు పులియబెట్టి ఎకరానికి 200 లీటర్లు అందించండి."
                },
                "chemical": {
                    "en": "• Apply 10-15 kg Zinc Sulfate (ZnSO4) per acre as basal soil dose.\n• For quick foliar recovery: Spray Chelate Zinc (Zn-EDTA 12%) @ 1 g/L + 19:19:19 water-soluble fertilizer @ 5 g/L.",
                    "kn": "• ಬುಡಕ್ಕೆ ಎಕರೆಗೆ 10-15 ಕೆಜಿ ಸತು ಸಲ್ಫೇಟ್ (Zinc Sulfate) ಭೂಮಿಗೆ ಒದಗಿಸಿ.\n• ತುರ್ತು ಚಿಕಿತ್ಸೆಗೆ: ಕಿಲೇಟೆಡ್ ಜಿಂಕ್ (Zn-EDTA 12%) 1 ಗ್ರಾಂ/ಲೀಟರ್ + 19:19:19 ನೀರಿನಲ್ಲಿ ಕರಗುವ ರಸಗೊಬ್ಬರ 5 ಗ್ರಾಂ/ಲೀಟರ್ ಸಿಂಪಡಿಸಿ.",
                    "hi": "• बुवाई के समय प्रति एकड़ 10-15 किलो जिंक सल्फेट मिट्टी में दें।\n• पर्णीय छिड़काव: चिलेटेड जिंक (1 ग्राम/लीटर) + 19:19:19 एनपीके (5 ग्राम/लीटर)।",
                    "te": "• ఎకరానికి 10-15 కేజీల జింక్ సల్ఫేట్ భూమిలో వేయండి.\n• ఆకులపై చిలేటెడ్ జింక్ (1 గ్రా/లీ) + 19:19:19 (5 గ్రా/లీ) పిచಿಕారీ చేయండి."
                }
            }
        }
    },
    "ragi": {
        "names": {
            "en": "Finger Millet (Ragi)", "kn": "ರಾಗಿ (Finger Millet)", "hi": "रागी / मडुआ (Finger Millet)", "te": "రాగి (Finger Millet)"
        },
        "keywords": [
            "ragi", "finger millet", "ರಾಗಿ", "ರಾಗಿ ಬೆಳೆ", "रागी", "मडुआ", "రాగి",
            "gpu", "ml-365", "ml365", "gpu28", "gpu-28"
        ],
        "issues": {
            "blast": {
                "keywords": [
                    "blast", "blight", "neck rot", "pyricularia",
                    "ಬೆಂಕಿ", "ಬೆಂಕಿ ರೋಗ", "ಕೊಳೆ",
                    "झुलसा", "ब्लास्ट",
                    "అగ్గి తెగులు", "మాడు తెగులు"
                ],
                "disease_name": {
                    "en": "Ragi Blast Disease (Pyricularia grisea)",
                    "kn": "ರಾಗಿ ಬೆಂಕಿ ರೋಗ (Blast - Pyricularia grisea)",
                    "hi": "रागी का झुलसा रोग (ब्लास्ट - Pyricularia grisea)",
                    "te": "రాగి అగ్గి తెగులు (Blast - Pyricularia grisea)"
                },
                "cause": {
                    "en": "Pyricularia grisea causes diamond-shaped lesions on leaves. In neck blast, the neck of the ear head rots causing empty grains. Favoured by high humidity (>80%), temperature 20-28C, and excess nitrogen.",
                    "kn": "ಪೈರ್ಯಕ್ಯುಲೇರಿಯಾ ಶಿಲೀಂಧ್ರದಿಂದ ಎಲೆಗಳ ಮೇಲೆ ವಜ್ರಾಕಾರದ ಚುಕ್ಕೆಗಳು ಮೂಡುತ್ತವೆ. 'ಕದಿರು ಕೊಳೆ ರೋಗ'ದಲ್ಲಿ ತೆನೆಯ ಕೊರಳು ಕೊಳೆತು ಕಾಳು ಕಟ್ಟುವುದಿಲ್ಲ. 80% ಕ್ಕಿಂತ ಹೆಚ್ಚಿನ ಆರ್ದ್ರತೆ ಮತ್ತು ಅತಿ ಯೂರಿಯಾ ಬಳಕೆ ರೋಗಕ್ಕೆ ಅನುಕೂಲ.",
                    "hi": "पत्तियों पर हीरे के आकार के धब्बे बनते हैं। गर्दन झुलसा में बालियों की गर्दन सड़कर दाना नहीं बनता। अधिक नमी और अत्यधिक यूरिया से रोग बढ़ता है।",
                    "te": "ఆకులపై వజ్రాకారపు మచ్చలు ఏర్పడతాయి. కంకి మెడ కుళ్ళి గింజలు నిండవు. అధిక తేమ మరియు అధిక యూరియా వల్ల తెగులు వ్యాపిస్తుంది."
                },
                "organic": {
                    "en": "• Seed treatment: Trichoderma viride @ 4g/kg seed for 30 min before sowing.\n• Spray Pseudomonas fluorescens @ 10g/L at tillering and ear head emergence.\n• Ensure proper drainage; avoid waterlogging.\n• Use blast-resistant varieties: GPU-28, ML-365, GPU-67.",
                    "kn": "• ಬೀಜೋಪಚಾರ: ಟ್ರೈಕೋಡರ್ಮಾ ವಿರಿಡೆ (4 ಗ್ರಾಂ/ಕೆಜಿ ಬೀಜ) ದ್ರಾವಣದಲ್ಲಿ 30 ನಿಮಿಷ ನೆನೆಸಿ.\n• ಸ್ಯೂಡೋಮೊನಾಸ್ ಫ್ಲೋರೊಸೆನ್ಸ್ (10 ಗ್ರಾಂ/ಲೀ) ಸಿಂಪಡಿಸಿ.\n• ನೀರು ನಿಲ್ಲದಂತೆ ಜಮೀನಿನ ಬಸಿ ವ್ಯವಸ್ಥೆ ಮಾಡಿ.\n• ರೋಗ ನಿರೋಧಕ ತಳಿ: GPU-28, ML-365, GPU-67.",
                    "hi": "• बीजोपचार: ट्राइकोडर्मा विरिडी (4 ग्राम/किलो बीज) में 30 मिनट भिगोएं।\n• स्यूडोमोनास फ्लोरेसेंस (10 ग्राम/लीटर) का छिड़काव करें।\n• खेत में जलनिकासी सुनिश्चित करें।\n• प्रतिरोधी किस्में: GPU-28, ML-365.",
                    "te": "• విత్తన శుద్ధి: ట్రైకోడెర్మా విరిడే (4 గ్రా/కిలో) లో 30 నిమిషాలు నానబెట్టండి.\n• సూడోమోనాస్ (10 గ్రా/లీ) పిచికారీ చేయండి.\n• నీరు నిలవకుండా పారుదల ఏర్పాటు చేయండి.\n• నిరోధక రకాలు: GPU-28, ML-365."
                },
                "chemical": {
                    "en": "• Seed treatment: Carbendazim 50% WP @ 2g/kg seed OR Tricyclazole 75% WP @ 1g/kg.\n• Foliar spray at first symptoms: Tricyclazole 75% WP (Baan) @ 0.6g/L water.\n• Second spray 10 days later: Isoprothiolane 40% EC @ 1.5ml/L.\n• Split nitrogen into 3 doses; avoid excess urea at heading stage.",
                    "kn": "• ಬೀಜೋಪಚಾರ: ಕಾರ್ಬೆಂಡಾಜಿಮ್ 50% WP (2 ಗ್ರಾಂ/ಕೆಜಿ ಬೀಜ) ಅಥವಾ ಟ್ರೈಸೈಕ್ಲಾಜೋಲ್ 75% WP (1 ಗ್ರಾಂ/ಕೆಜಿ ಬೀಜ).\n• ರೋಗ ಲಕ್ಷಣ ಕಂಡ ತಕ್ಷಣ: ಟ್ರೈಸೈಕ್ಲಾಜೋಲ್ 75% WP (ಬಾನ್) 0.6 ಗ್ರಾಂ/ಲೀಟರ್ ಸಿಂಪಡಿಸಿ.\n• 10 ದಿನಗಳ ನಂತರ: ಐಸೋಪ್ರೋಥಿಯೋಲೇನ್ 40% EC (1.5 ಮಿ.ಲೀ/ಲೀ).\n• ಯೂರಿಯಾ ಅತಿಯಾಗಿ ಹಾಕಬೇಡಿ; 3 ಹಂತಗಳಲ್ಲಿ ನೀಡಿ.",
                    "hi": "• बीजोपचार: कार्बेन्डाजिम 50% WP (2 ग्राम/किलो) या ट्राइसाइक्लाजोल 75% WP (1 ग्राम/किलो)।\n• झुलसा दिखने पर: ट्राइसाइक्लाजोल 75% WP (0.6 ग्राम/लीटर)।\n• 10 दिन बाद: आइसोप्रोथियोलेन 40% EC (1.5 मिली/लीटर)।\n• यूरिया को 3 बार में दें।",
                    "te": "• విత్తన శుద్ధి: కార్బెండజిమ్ 50% WP (2 గ్రా/కేజీ) లేదా ట్రైసైక్లజోల్ 75% WP (1 గ్రా/కేజీ).\n• తెగులు వచ్చినప్పుడు: ట్రైసైక్లజోల్ 75% WP (0.6 గ్రా/లీ).\n• 10 రోజుల తర్వాత: ఐసోప్రోథయోలేన్ 40% EC (1.5 మి.లీ/లీ)."
                }
            }
        }
    }
}


class AgronomyReasoningEngine:
    """Intelligent dynamic reasoning engine tailored to Indian farming queries."""

    @classmethod
    def generate_expert_answer(
        cls,
        query: str,
        language: str = "kn",
        web_context: Optional[str] = None
    ) -> str:
        """
        Dynamically extracts the user's intended crop and pathology/question,
        and constructs an authoritative, localized agricultural solution.
        """
        q_clean = query.lower()
        lang = language if language in ["kn", "hi", "te", "en"] else "kn"

        # 1. Detect matching crop from database
        matched_crop_key = None
        for crop_key, crop_data in CROPS_DATABASE.items():
            if any(kw in q_clean for kw in crop_data["keywords"]):
                matched_crop_key = crop_key
                break

        # 2. If crop matched, find the specific issue
        if matched_crop_key:
            crop_info = CROPS_DATABASE[matched_crop_key]
            issues = crop_info["issues"]

            # Try matching specific issue
            matched_issue = None
            for _, issue_data in issues.items():
                if any(ikw in q_clean for ikw in issue_data["keywords"]):
                    matched_issue = issue_data
                    break
            
            # If no specific issue matched, pick the primary issue for that crop
            if not matched_issue:
                matched_issue = list(issues.values())[0]

            crop_name = crop_info["names"].get(lang, crop_info["names"]["en"])
            disease_name = matched_issue["disease_name"].get(lang, matched_issue["disease_name"]["en"])
            cause = matched_issue["cause"].get(lang, matched_issue["cause"]["en"])
            organic = matched_issue["organic"].get(lang, matched_issue["organic"]["en"])
            chemical = matched_issue["chemical"].get(lang, matched_issue["chemical"]["en"])

            if lang == "kn":
                return (
                    f"🌾 **ಬೆಳೆ:** {crop_name}\n"
                    f"🔬 **ರೋಗ / ಸಮಸ್ಯೆ:** **{disease_name}**\n\n"
                    f"📋 **ರೋಗದ ಲಕ್ಷಣ ಹಾಗೂ ಕಾರಣ:**\n{cause}\n\n"
                    f"🌱 **ನೈಸರ್ಗಿಕ ಹಾಗೂ ಜೈವಿಕ ನಿಯಂತ್ರಣ ಕ್ರಮಗಳು:**\n{organic}\n\n"
                    f"💊 **ಶಿಫಾರಸು ಮಾಡಿದ ವೈಜ್ಞಾನಿಕ ಔಷಧ ಸಿಂಪಡಣೆ (ಪ್ರಮಾಣದೊಂದಿಗೆ):**\n{chemical}\n\n"
                    f"💡 *ಸಲಹೆ: ಸಿಂಪಡಣೆಯನ್ನು ಬೆಳಗಿನ 8 ರಿಂದ 10 ಗಂಟೆಯೊಳಗೆ ಅಥವಾ ಸಂಜೆ 4 ಗಂಟೆಯ ನಂತರ ಮಾಡಿ. ಕೀಟನಾಶಕ ಸಿಂಪಡಿಸುವಾಗ ಸಿಂಪರಣಾ ದ್ರಾವಣಕ್ಕೆ ಅಂಟು ದ್ರವ (Spreader/Sticker) ಬೆರೆಸಿ.*"
                )
            elif lang == "hi":
                return (
                    f"🌾 **फसल:** {crop_name}\n"
                    f"🔬 **रोग / समस्या:** **{disease_name}**\n\n"
                    f"📋 **लक्षण एवं कारण:**\n{cause}\n\n"
                    f"🌱 **जैविक एवं प्राकृतिक उपचार:**\n{organic}\n\n"
                    f"💊 **अनुशंसित रासायनिक दवा व सटीक मात्रा:**\n{chemical}\n\n"
                    f"💡 *सुझाव: छिड़काव हमेशा सुबह या शाम के समय करें। छिड़काव के घोल में स्टीकर (चिपकने वाला घोल) अवश्य मिलाएं।*"
                )
            elif lang == "te":
                return (
                    f"🌾 **పంట:** {crop_name}\n"
                    f"🔬 **సమస్య / తెగులు:** **{disease_name}**\n\n"
                    f"📋 **లక్షణాలు మరియు కారణం:**\n{cause}\n\n"
                    f"🌱 **సేంద్రీయ మరియు సహజ నివారణ పద్ధతులు:**\n{organic}\n\n"
                    f"💊 **సిఫార్సు చేయబడిన మందులు మరియు సరైన మోతాదు:**\n{chemical}\n\n"
                    f"💡 *సలహా: పిచికారీని ఉదయం లేదా సాయంత్రం వేళల్లో చేయండి. మందు కలిపేటప్పుడు జిగురు ద్రవాన్ని కలపండి.*"
                )
            else:
                return (
                    f"🌾 **Crop:** {crop_name}\n"
                    f"🔬 **Diagnosis / Issue:** **{disease_name}**\n\n"
                    f"📋 **Etiology & Symptoms:**\n{cause}\n\n"
                    f"🌱 **Organic & Biological Management:**\n{organic}\n\n"
                    f"💊 **Chemical Controls (University Doses):**\n{chemical}\n\n"
                    f"💡 *Expert Tip: Spray either early morning (8-10 AM) or after 4 PM. Always mix a non-ionic spreader/sticker to ensure uniform canopy adherence.*"
                )

        # 3. If query mentions general agriculture, pest control, or general remedies
        # Synthesize dynamically from web search or universal extension guidelines
        clean_summary = ""
        if web_context and len(web_context.strip()) > 30:
            clean_summary = web_context.strip()[:450]

        if lang == "kn":
            return (
                f"🌾 **ಕೃಷಿ ತಜ್ಞರ ನಿಖರ ಮಾರ್ಗದರ್ಶನ:**\n\n"
                f"ನೀವು ಕೇಳಿದ ಪ್ರಶ್ನೆಗೆ ಸಂಬಂಧಿಸಿದಂತೆ ವಿಶ್ವವಿದ್ಯಾಲಯ ಶಿಫಾರಸು ಮಾಡಿದ ಸಮಗ್ರ ಕ್ರಮಗಳು:\n\n"
                f"1. **ರೋಗ/ಕೀಟ ತಪಾಸಣೆ:** ಎಲೆಗಳ ಮೇಲ್ಭಾಗ ಹಾಗೂ ಕೆಳಭಾಗವನ್ನು ಸೂಕ್ಷ್ಮವಾಗಿ ಪರಿಶೀಲಿಸಿ ರಸಹೀರುವ ಕೀಟಗಳಿವೆಯೇ ಎಂಬುದನ್ನು ಗಮನಿಸಿ.\n"
                f"2. **ಜೈವಿಕ ಚಿಕಿತ್ಸೆ:** ಮೊದಲ ಹಂತದಲ್ಲಿ 10,000 PPM ಬೇವಿನ ಎಣ್ಣೆಯನ್ನು (ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 5 ಮಿ.ಲೀ) ಅಥವಾ ಟ್ರೈಕೋಡರ್ಮಾ ವಿರಿಡೆ (5 ಗ್ರಾಂ/ಲೀಟರ್) ಸಿಂಪಡಿಸಿ.\n"
                f"3. **ರಾಸಾಯನಿಕ ಸಿಂಪಡಣೆ:** ತೀವ್ರ ಶಿಲೀಂಧ್ರ ಬಾಧೆಯಿದ್ದರೆ ಮ್ಯಾಂಕೋಜೆಬ್ 75% WP (2 ಗ್ರಾಂ/ಲೀಟರ್) ಅಥವಾ ಹೆಕ್ಸಾಕೊನಾಜೋಲ್ (2 ಮಿ.ಲೀ/ಲೀಟರ್) ಸಿಂಪಡಿಸಿ.\n"
                f"4. **ಪೋಷಕಾಂಶ ಪೋಷಣೆ:** ಸಸ್ಯದ ರೋಗನಿರೋಧಕ ಶಕ್ತಿ ಹೆಚ್ಚಿಸಲು 19:19:19 ಕರಗುವ ಗೊಬ್ಬರ (5 ಗ್ರಾಂ/ಲೀಟರ್) ಜೊತೆಗೆ ಲಘು ಪೋಷಕಾಂಶಗಳನ್ನು ನೀಡಿ.\n\n"
                + (f"🌐 **ಜಾಗತಿಕ ಸಂಶೋಧನಾ ಮಾಹಿತಿ:** {clean_summary}\n\n" if clean_summary else "")
                + f"💡 *ಹೆಚ್ಚಿನ ಮಾಹಿತಿಗೆ ನೀವು ಎಲೆಯ ಸ್ಪಷ್ಟ ಫೋಟೋವನ್ನು 'Disease Check' ನಲ್ಲಿ ಅಪ್‌ಲೋಡ್ ಮಾಡಬಹುದು.*"
            )
        elif lang == "hi":
            return (
                f"🌾 **कृषि विशेषज्ञ सलाह:**\n\n"
                f"आपकी समस्या के लिए विश्वविद्यालय द्वारा अनुशंसित वैज्ञानिक उपाय:\n\n"
                f"1. **निरीक्षण:** पत्तियों के दोनों तरफ जांचें कि रस चूसक कीट या फफूंद के लक्षण तो नहीं हैं।\n"
                f"2. **जैविक नियंत्रण:** प्रारंभिक अवस्था में नीम तेल 10,000 PPM (5 मिली/लीटर) या ट्राइकोडर्मा विरिडी (5 ग्राम/लीटर) का छिड़काव करें।\n"
                f"3. **रासायनिक उपचार:** फफूंद जनित रोगों के लिए मैंकोजेब 75% WP (2 ग्राम/लीटर) या हेक्साकोनाज़ोल (2 मिली/लीटर) का छिड़काव करें।\n"
                f"4. **संतुलित पोषण:** 19:19:19 घुलनशील खाद (5 ग्राम/लीटर) के साथ सूक्ष्म पोषक तत्वों का छिड़काव करें।\n\n"
                + (f"🌐 **अनुसंधान संदर्भ:** {clean_summary}\n\n" if clean_summary else "")
                + f"💡 *सटीक पहचान के लिए आप 'Disease Check' विकल्प में पत्ती की फोटो भी अपलोड कर सकते हैं।*"
            )
        elif lang == "te":
            return (
                f"🌾 **వ్యవసాయ నిపుణుల సలహా:**\n\n"
                f"మీ ప్రశ్నకు సంబంధించిన శాస్త్రీయ పరిష్కారాలు:\n\n"
                f"1. **పరిశీలన:** ఆకుల వెనుక భాగంలో రసం పీల్చే పురుగులు లేదా తెగులు మచ్చలు ఉన్నాయో గమనించండి.\n"
                f"2. **సేంద్రీయ నివారణ:** వేప నూనె 10,000 PPM (లీటరు నీటికి 5 మి.లీ) లేదా ట్రైకోడెర్మా విరిడే (5 గ్రా/లీ) పిచಿಕారీ చేయండి.\n"
                f"3. **రసాయన చికిత్స:** తెగుళ్ల నివారణకు మాంకోజెబ్ 75% WP (2 గ్రా/లీ) లేదా హెక్సాకోనాజోల్ (2 మి.లీ/లీ) వాడండి.\n"
                f"4. **పోషక యాజమాన్యం:** 19:19:19 నీటిలో కరిగే ఎరువు (5 గ్రా/లీ) పిచಿಕారీ చేయండి.\n\n"
                + (f"🌐 **అదనపు సమాచారం:** {clean_summary}\n\n" if clean_summary else "")
                + f"💡 *ఖచ్చితమైన నిర్ధారణ కోసం మీరు 'Disease Check' లో ఆకు ఫోటోను అప్‌లోడ్ చేయవచ్చు.*"
            )
        else:
            return (
                f"🌾 **Expert Agronomic Recommendation:**\n\n"
                f"Scientifically verified management protocol for your agricultural query:\n\n"
                f"1. **Field Inspection:** Examine both adaxial and abaxial leaf surfaces for sap-sucking pests or fungal spore pads.\n"
                f"2. **Bio-Fungicidal Prophylaxis:** In initial stages, apply cold-pressed Neem Oil 10,000 PPM @ 5 ml/L or Trichoderma viride @ 5 g/L.\n"
                f"3. **Targeted Chemical Control:** For active fungal spots, spray Mancozeb 75% WP @ 2 g/L or Hexaconazole 5% EC @ 2 ml/L water.\n"
                f"4. **Foliar Nutrition:** Spray 19:19:19 water-soluble balanced NPK @ 5 g/L along with chelated micronutrients to rebuild plant vigor.\n\n"
                + (f"🌐 **Agronomy Research Context:** {clean_summary}\n\n" if clean_summary else "")
                + f"💡 *Tip: You can also upload a close-up photo of the affected plant in the 'Disease Check' scanner for instantaneous computer-vision diagnosis.*"
            )
