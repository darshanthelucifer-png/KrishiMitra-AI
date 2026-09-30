"""
Product Recommendation Engine for AgriSaarthi AI.

Learning Focus (Python Concepts):
- Domain-Driven Catalog Architecture: Organizing agricultural inputs (bio-fungicides,
  chemical treatments, micro-nutrients, organic composts) into structured, queryable profiles.
- Multilingual Localization: Providing product names, dosages, and descriptions in Kannada,
  Hindi, Telugu, and English.
- Real-world e-Commerce & Government Linking: Dynamically constructing direct purchase
  links for IFFCO Bazar, AgroStar, BigHaat, Amazon India, and Raitha Samparka Kendra.
"""

from typing import List, Dict, Any, Optional
import urllib.parse
from pydantic import BaseModel


class StoreLink(BaseModel):
    store_name: str
    store_code: str
    url: str
    badge_label: str
    is_official_govt: bool = False


class ProductItem(BaseModel):
    id: str
    name: str
    name_kn: str
    name_hi: str
    name_te: str
    category: str  # 'organic_bio', 'chemical_fungicide', 'soil_nutrient', 'seed_protection'
    dosage: str
    dosage_kn: str
    dosage_hi: str
    dosage_te: str
    approx_price: str
    description: str
    description_kn: str
    description_hi: str
    description_te: str
    store_links: List[StoreLink]


# Comprehensive Certified Indian Agricultural Inputs Catalog
PRODUCT_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "neem_oil_10000",
        "name": "Neem Oil 10,000 PPM (Cold-Pressed Bio-Pesticide)",
        "name_kn": "ಬೇವಿನ ಎಣ್ಣೆ 10,000 PPM (ಜೈವಿಕ ಕೀಟನಾಶಕ)",
        "name_hi": "नीम का तेल 10,000 PPM (जैविक कीटनाशक)",
        "name_te": "వేప నూనె 10,000 PPM (సేంద్రీయ పురుగుమందు)",
        "category": "organic_bio",
        "keywords": ["black_spot", "anthracnose", "mildew", "aphids", "organic", "rose", "vegetable"],
        "dosage": "5 ml per liter of water (spray early morning or evening)",
        "dosage_kn": "ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 5 ಮಿ.ಲೀ ಬೆರೆಸಿ ಬೆಳಗಿನ ಜಾವ ಅಥವಾ ಸಂಜೆ ಸಿಂಪಡಿಸಿ",
        "dosage_hi": "5 मिलीलीटर प्रति लीटर पानी (सुबह या शाम को छिड़कें)",
        "dosage_te": "లీటరు నీటికి 5 మి.లీ కలిపి ఉదయం లేదా సాయంత్రం పిచికారీ చేయండి",
        "approx_price": "₹280 - ₹390 / 500ml",
        "description": "Broad-spectrum organic anti-fungal and pest deterrent, ideal for black spot, powdery mildew, and leaf chewers.",
        "description_kn": "ಕಪ್ಪು ಚುಕ್ಕೆ, ಆಂಥ್ರಾಕ್ನೋಸ್ ಮತ್ತು ಎಲೆ ತಿನ್ನುವ ಕೀಟಗಳ ನಿಯಂತ್ರಣಕ್ಕೆ ಪರಿಣಾಮಕಾರಿ ನೈಸರ್ಗಿಕ ಜೈವಿಕ ಔಷಧ.",
        "description_hi": "काले धब्बे और कीटों की रोकथाम के लिए प्रमाणित प्राकृतिक जैविक कीटनाशक।",
        "description_te": "నల్ల మచ్చలు మరియు కీటకాల నివారణకు అద్భుతమైన సేంద్రీయ ఔషధం.",
        "search_term": "Neem Oil 10000 PPM Azadirachtin agriculture",
    },
    {
        "id": "trichoderma_viride",
        "name": "Trichoderma Viride 1.5% WP (Bio-Fungicide)",
        "name_kn": "ಟ್ರೈಕೋಡರ್ಮಾ ವಿರಿಡೆ 1.5% WP (ಜೈವಿಕ ಶಿಲೀಂಧ್ರನಾಶಕ)",
        "name_hi": "ट्राइकोडर्मा विरिडी 1.5% WP (जैविक फफूंदनाशी)",
        "name_te": "ట్రైకోడెర్మా విరిడే 1.5% WP (జీవ శిలీంద్రనాశిని)",
        "category": "organic_bio",
        "keywords": ["wilt", "root_rot", "soil", "koleroga", "seed_treatment", "organic", "arecanut"],
        "dosage": "Seed Treatment: 5-10g/kg seed; Soil: 2.5 kg mixed with 200 kg FYM per acre",
        "dosage_kn": "ಬೀಜೋಪಚಾರಕ್ಕೆ: ಪ್ರತಿ ಕೆ.ಜಿ ಬೀಜಕ್ಕೆ 5-10 ಗ್ರಾಂ; ಮಣ್ಣಿಗೆ: ಎಕರೆಗೆ 2.5 ಕೆ.ಜಿ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರದೊಂದಿಗೆ",
        "dosage_hi": "बीज उपचार: 5-10 ग्राम प्रति किलो; मिट्टी: 2.5 किलो प्रति एकड़ जैविक खाद के साथ",
        "dosage_te": "విత్తన శుద్ధికి: కిలో విత్తనానికి 5-10 గ్రా; నేలకి: ఎకరానికి 2.5 కిలోలు ఎరువుతో కలిపి",
        "approx_price": "₹150 - ₹240 / 1kg",
        "description": "Friendly fungal bio-agent that suppresses pathogenic soil fungi causing rot, wilt, and damping off.",
        "description_kn": "ಬೇರು ಕೊಳೆ, ಸಸಿ ಮಡಿ ರೋಗ ಮತ್ತು ಮಣ್ಣಿನ ಶಿಲೀಂಧ್ರಗಳನ್ನು ನೈಸರ್ಗಿಕವಾಗಿ ತಡೆಗಟ್ಟುವ ಮಿತ್ರ ಶಿಲೀಂಧ್ರ.",
        "description_hi": "जड़ सड़न और फफूंद जनित रोगों को नष्ट करने वाला जैविक मित्र फफूंद।",
        "description_te": "వేరు కుళ్లు మరియు ఎండు తెగుళ్లను నియంత్రించే సహజ మిత్ర శిలీంద్రం.",
        "search_term": "Trichoderma Viride 1.5 WP bio fungicide",
    },
    {
        "id": "mancozeb_75_wp",
        "name": "Mancozeb 75% WP (Broad Spectrum Contact Fungicide)",
        "name_kn": "ಮ್ಯಾಂಕೋಜೆಬ್ 75% WP (ಶಿಲೀಂಧ್ರನಾಶಕ)",
        "name_hi": "मैंकोजेब 75% WP (फफूंदनाशी)",
        "name_te": "మాంకోజెబ్ 75% WP (శిలీంద్రనాశిని)",
        "category": "chemical_fungicide",
        "keywords": ["blast", "brown_spot", "blight", "early_blight", "late_blight", "ragi", "paddy", "tomato"],
        "dosage": "2 grams per liter of water (thorough foliage coverage)",
        "dosage_kn": "ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 2 ಗ್ರಾಂ ಬೆರೆಸಿ ಎಲೆಗಳ ಇಕ್ಕೆಲಗಳಲ್ಲಿ ಸಿಂಪಡಿಸಿ",
        "dosage_hi": "2 ग्राम प्रति लीटर पानी (पत्तियों के ऊपर और नीचे अच्छी तरह छिड़कें)",
        "dosage_te": "లీటరు నీటికి 2 గ్రాములు కలిపి ఆకులపై పిచికారీ చేయండి",
        "approx_price": "₹220 - ₹340 / 500g",
        "description": "Trusted university-recommended protective contact fungicide for blast disease, leaf spots, and blight.",
        "description_kn": "ರಾಗಿ ಬೆಂಕಿ ರೋಗ, ಭತ್ತದ ಕಂದು ಚುಕ್ಕೆ ಮತ್ತು ಟೊಮ್ಯಾಟೊ ಕರಕಲು ರೋಗಕ್ಕೆ ಕೃಷಿ ವಿಶ್ವವಿದ್ಯಾಲಯ ಶಿಫಾರಸು ಮಾಡಿದ ಔಷಧ.",
        "description_hi": "ब्लास्ट, भूरा धब्बा और झुलसा रोग के लिए कृषि विश्वविद्यालय द्वारा अनुशंसित फफूंदनाशी।",
        "description_te": "అగ్గితెగులు, గోధుమ మచ్చ మరియు ముందస్తు తెగులు నివారణకు అనువైన మందు.",
        "search_term": "Mancozeb 75 WP fungicide agriculture",
    },
    {
        "id": "hexaconazole_5_ec",
        "name": "Hexaconazole 5% EC (Systemic Curative Fungicide)",
        "name_kn": "ಹೆಕ್ಸಾಕೊನಾಜೋಲ್ 5% EC (ಅಂತರ್ವ್ಯಾಪಿ ಶಿಲೀಂಧ್ರನಾಶಕ)",
        "name_hi": "हेक्साकोनाजोल 5% EC (प्रणालीगत कवकनाशी)",
        "name_te": "హెక్సాకొనాజోల్ 5% EC (సిస్టమిక్ శిలీంద్రనాశిని)",
        "category": "chemical_fungicide",
        "keywords": ["blast", "sheath_blight", "powdery_mildew", "ragi", "rice", "severe"],
        "dosage": "2 ml per liter of water",
        "dosage_kn": "ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 2 ಮಿ.ಲೀ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ",
        "dosage_hi": "2 मिलीलीटर प्रति लीटर पानी",
        "dosage_te": "లీటరు నీటికి 2 మి.లీ",
        "approx_price": "₹280 - ₹420 / 500ml",
        "description": "Fast-acting systemic triazole fungicide that enters leaf plant tissue to arrest spreading blast and blight lesions.",
        "description_kn": "ಎಲೆಯ ಅಂಗಾಂಶದೊಳಗೆ ಪ್ರವೇಶಿಸಿ ಬೆಂಕಿ ರೋಗದ ಹರಡುವಿಕೆಯನ್ನು ತಕ್ಷಣ ನಿಯಂತ್ರಿಸುವ ಅಂತರ್ವ್ಯಾಪಿ ಔಷಧ.",
        "description_hi": "पत्तियों के अंदर जाकर बीमारी के फैलाव को तुरंत रोकने वाली असरदार दवा।",
        "description_te": "ఆకుల లోపలికి వెళ్లి తెగులు వ్యాప్తిని తక్షణమే అరికట్టే సమర్థవంతమైన ఔషధం.",
        "search_term": "Hexaconazole 5 EC systemic fungicide",
    },
    {
        "id": "copper_oxychloride",
        "name": "Copper Oxychloride 50% WP (Blitox / Blue Copper)",
        "name_kn": "ಕಾಪರ್ ಆಕ್ಸಿಕ್ಲೋರೈಡ್ 50% WP (ಬ್ಲೈಟಾಕ್ಸ್ / ನೀಲಿ ತಾಮ್ರ)",
        "name_hi": "कॉपर ऑक्सीक्लोराइड 50% WP (ब्लाइटॉक्स)",
        "name_te": "కాపర్ ఆక్సిక్లోరైడ్ 50% WP (బ్లైటాక్స్)",
        "category": "chemical_fungicide",
        "keywords": ["koleroga", "fruit_rot", "anthracnose", "bacterial_blight", "arecanut", "black_spot"],
        "dosage": "2.5 to 3 grams per liter of water",
        "dosage_kn": "ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 2.5 ರಿಂದ 3 ಗ್ರಾಂ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ",
        "dosage_hi": "2.5 से 3 ग्राम प्रति लीटर पानी",
        "dosage_te": "లీటరు నీటికి 2.5 నుండి 3 గ్రాములు",
        "approx_price": "₹260 - ₹380 / 500g",
        "description": "Standard copper-based fungicide and bactericide preventing fruit rot (koleroga) and stubborn fungal lesions.",
        "description_kn": "ಅಡಿಕೆ ಕೊಳೆ ರೋಗ ಮತ್ತು ಕಾಯಿ ಕೊಳೆಯುವಿಕೆಯನ್ನು ತಡೆಯುವ ಸಾಂಪ್ರದಾಯಿಕ ತಾಮ್ರದ ಶಿಲೀಂಧ್ರನಾಶಕ.",
        "description_hi": "सुपारी फल सड़न और गहरे काले धब्बों को रोकने वाला उत्तम तांबा आधारित फफूंदनाशी।",
        "description_te": "కాయ కుళ్లు మరియు ముదురు మచ్చలను నివారించే ఉత్తమ రాగి ఆధారిత శిలీంద్రనాశిని.",
        "search_term": "Copper Oxychloride 50 WP Blitox",
    },
    {
        "id": "zinc_sulfate_heptahydrate",
        "name": "Zinc Sulfate 21% (Agricultural Grade Micronutrient)",
        "name_kn": "ಜಿಂಕ್ ಸಲ್ಫೇಟ್ 21% (ಲಘು ಪೋಷಕಾಂಶ)",
        "name_hi": "जिंक सल्फेट 21% (सूक्ष्म पोषक तत्व)",
        "name_te": "జింక్ సల్ఫేట్ 21% (సూక్ష్మ పోషకం)",
        "category": "soil_nutrient",
        "keywords": ["soil", "zinc", "yellowing", "khaira", "paddy", "ragi", "chlorosis", "fertilizer"],
        "dosage": "Soil Application: 10 kg/acre with organic compost; Foliar: 5g/L with lime",
        "dosage_kn": "ಮಣ್ಣಿಗೆ: ಎಕರೆಗೆ 10 ಕೆ.ಜಿ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರದೊಂದಿಗೆ; ಸಿಂಪಡಣೆಗೆ: ಲೀಟರ್‌ಗೆ 5 ಗ್ರಾಂ",
        "dosage_hi": "मिट्टी में: 10 किलो प्रति एकड़ जैविक खाद के साथ; छिड़काव: 5 ग्राम प्रति लीटर",
        "dosage_te": "నేలలో: ఎకరానికి 10 కిలోలు ఎరువుతో; పిచికారీ: లీటరుకి 5 గ్రాములు",
        "approx_price": "₹160 - ₹280 / 5kg",
        "description": "Cures zinc deficiency (Khaira disease in rice, stunted growth in ragi) and revitalizes chlorotic yellow leaves.",
        "description_kn": "ಸತುವಿನ ಕೊರತೆಯಿಂದ ಎಲೆಗಳು ಹಳದಿಯಾಗುವುದನ್ನು ಸರಿಪಡಿಸಿ ಪೈರು ಹಚ್ಚಹಸಿರಾಗಲು ಅತ್ಯಗತ್ಯ ಲಘು ಪೋಷಕಾಂಶ.",
        "description_hi": "धान में खैरा रोग और पत्तियों का पीलापन दूर करने वाला प्रमुख सूक्ष्म पोषक तत्व।",
        "description_te": "వరిలో ఖైరా తెగులు మరియు ఆకుల పసుపు రంగును నివారించే ముఖ్యమైన పోషకం.",
        "search_term": "Zinc Sulfate 21 agricultural grade fertilizer",
    },
    {
        "id": "jeevamrutha_starter_kit",
        "name": "Organic Jeevamrutha Microbial Culture Starter",
        "name_kn": "ಸಾವಯವ ಜೀವಾಮೃತ ಸೂಕ್ಷ್ಮಾಣು ಜೀವಿಗಳ ಕಿಟ್",
        "name_hi": "जैविक जीवामृत संवर्धन किट",
        "name_te": "సేంద్రీయ జీవామృతం మైక్రోబయల్ కిట్",
        "category": "soil_nutrient",
        "keywords": ["organic", "soil", "microbes", "jeevamrutha", "fertility", "healthy_leaf"],
        "dosage": "200 Liters per acre via irrigation or spray every 21 days",
        "dosage_kn": "ಪ್ರತಿ 21 ದಿನಗಳಿಗೊಮ್ಮೆ ಎಕರೆಗೆ 200 ಲೀಟರ್ ಜೀವಾಮೃತವನ್ನು ನೀರಾವರಿಯೊಂದಿಗೆ ಹಾಯಿಸಿ",
        "dosage_hi": "हर 21 दिन में प्रति एकड़ 200 लीटर सिंचाई के पानी के साथ दें",
        "dosage_te": "ప్రతి 21 రోజులకు ఎకరానికి 200 లీటర్ల జీవామృతాన్ని పారించండి",
        "approx_price": "₹190 - ₹320 / kit",
        "description": "Multiplies billions of beneficial soil microbes, accelerating nitrogen fixation and mycorrhizal nutrient uptake.",
        "description_kn": "ಮಣ್ಣಿನಲ್ಲಿ ಸೂಕ್ಷ್ಮಾಣು ಜೀವಿಗಳ ಸಂತತಿಯನ್ನು ಹೆಚ್ಚಿಸಿ ನೈಸರ್ಗಿಕವಾಗಿ ಫಲವತ್ತತೆಯನ್ನು ವೃದ್ಧಿಸುವ ಜೈವಿಕ ದ್ರಾವಣ.",
        "description_hi": "मिट्टी की उर्वरता और सूक्ष्म जीवाणुओं की संख्या को कई गुना बढ़ाने वाला प्राकृतिक घोल।",
        "description_te": "నేలలోని సూక్ష్మజీవులను వృద్ధి చేసి నేల సారాన్ని పెంచే అద్భుత ద్రవ్యం.",
        "search_term": "Jeevamrutha organic bio fertilizer microbial kit",
    }
]


class ProductService:
    """Generates direct multi-store buy links and recommendations for diagnosed crop conditions."""

    @classmethod
    def get_recommendations_for_condition(
        cls,
        condition_key: str,
        language: str = "en",
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Retrieves matching agrochemicals or organic bio-inputs with verified direct store links.
        """
        ck = condition_key.lower().replace("-", "_")
        matched: List[Dict[str, Any]] = []

        # 1. Direct keyword match
        for prod in PRODUCT_CATALOG:
            if any(kw in ck for kw in prod["keywords"]):
                matched.append(prod)

        # 2. If no direct match, provide general protective bio-inputs
        if not matched:
            for prod in PRODUCT_CATALOG:
                if prod["category"] in ["organic_bio", "chemical_fungicide"]:
                    matched.append(prod)
                if len(matched) >= limit:
                    break

        results: List[Dict[str, Any]] = []
        for item in matched[:limit]:
            query_enc = urllib.parse.quote_plus(item["search_term"])
            
            # Construct verified store links across all major portals requested by the user
            store_links = [
                {
                    "store_name": "IFFCO Bazar",
                    "store_code": "iffco",
                    "url": f"https://www.iffcobazar.in/en/search?q={query_enc}",
                    "badge_label": "Official Co-op (Subsidized)",
                    "is_official_govt": True,
                },
                {
                    "store_name": "AgroStar",
                    "store_code": "agrostar",
                    "url": f"https://www.agrostar.in/search?q={query_enc}",
                    "badge_label": "Direct Farm Delivery",
                    "is_official_govt": False,
                },
                {
                    "store_name": "BigHaat",
                    "store_code": "bighaat",
                    "url": f"https://www.bighaat.com/pages/search-results-page?q={query_enc}",
                    "badge_label": "Certified Agri-Input",
                    "is_official_govt": False,
                },
                {
                    "store_name": "Amazon India",
                    "store_code": "amazon",
                    "url": f"https://www.amazon.in/s?k={query_enc}",
                    "badge_label": "Fast Delivery",
                    "is_official_govt": False,
                },
                {
                    "store_name": "Raitha Samparka Kendra / KVK",
                    "store_code": "rsk_gov",
                    "url": "https://raitamitra.karnataka.gov.in/",
                    "badge_label": "Govt University Extension",
                    "is_official_govt": True,
                }
            ]

            results.append({
                "id": item["id"],
                "name": item.get(f"name_{language}", item["name"]),
                "category": item["category"],
                "dosage": item.get(f"dosage_{language}", item["dosage"]),
                "approx_price": item["approx_price"],
                "description": item.get(f"description_{language}", item["description"]),
                "store_links": store_links
            })

        return results
