import type { Language } from '../types';

export interface TranslationStrings {
  appName: string;
  appSubtitle: string;
  navHome: string;
  navChat: string;
  navDisease: string;
  navWeather: string;
  navLand: string;
  navProfile: string;
  login: string;
  register: string;
  logout: string;
  phoneNumber: string;
  password: string;
  confirmPassword: string;
  submit: string;
  save: string;
  cancel: string;
  delete: string;
  loading: string;
  welcomeBack: string;
  farmerName: string;
  preferredLanguage: string;
  gpsLocation: string;
  detectLocation: string;
  createProfile: string;
  editProfile: string;
  noProfilesYet: string;
  quickActions: string;
  askAiTitle: string;
  askAiDesc: string;
  diseaseCheckTitle: string;
  diseaseCheckDesc: string;
  weatherTitle: string;
  weatherDesc: string;
  kannadaBooksTitle: string;
  kannadaBooksDesc: string;
  chatPlaceholder: string;
  chatSend: string;
  sourcesTitle: string;
  sourceBook: string;
  page: string;
  copy: string;
  copied: string;
  listen: string;
  stopListening: string;
  voiceInput: string;
  micDenied: string;
  recordingVoice: string;
  groundedDisclaimer: string;
  sampleQuestion1: string;
  sampleQuestion2: string;
  sampleQuestion3: string;
  recommendationsTitle: string;
  recommendationsSubtitle: string;
  generateRecommendations: string;
  selectCrop: string;
  selectSoil: string;
  urgentAlert: string;
  highPriority: string;
  routineAction: string;
  sourceLiterature: string;
  retakePhoto: string;
  analyzeDisease: string;
  analyzing: string;
  healthStatus: string;
  healthyPlant: string;
  diseaseDetected: string;
  confidence: string;
  symptoms: string;
  treatmentProtocol: string;
  organicRemedy: string;
  chemicalSpray: string;
  culturalPractices: string;
  uploadHint: string;
}

export const translations: Record<Language, TranslationStrings> = {
  kn: {
    appName: 'ಕೃಷಿಮಿತ್ರ AI',
    appSubtitle: 'ರೈತರ ಬುದ್ಧಿವಂತ ಡಿಜಿಟಲ್ ಸಹಾಯಕ',
    navHome: 'ಮುಖಪುಟ',
    navChat: 'ಪ್ರಶ್ನೋತ್ತರ',
    navDisease: 'ರೋಗ ಪತ್ತೆ',
    navWeather: 'ಹವಾಮಾನ',
    navLand: 'ಭೂಮಿ ಯೋಜನೆ',
    navProfile: 'ರೈತರ ವಿವರ',
    login: 'ಲಾಗಿನ್',
    register: 'ನೋಂದಣಿ',
    logout: 'ನಿರ್ಗಮಿಸಿ',
    phoneNumber: 'ಮೊಬೈಲ್ ಸಂಖ್ಯೆ',
    password: 'ಗುಪ್ತಪದ (ಪಾಸ್‌ವರ್ಡ್)',
    confirmPassword: 'ಪಾಸ್‌ವರ್ಡ್ ಖಚಿತಪಡಿಸಿ',
    submit: 'ಸಲ್ಲಿಸಿ',
    save: 'ಉಳಿಸಿ',
    cancel: 'ರದ್ದುಮಾಡಿ',
    delete: 'ಅಳಿಸಿ',
    loading: 'ದಯವಿಟ್ಟು ನಿರೀಕ್ಷಿಸಿ...',
    welcomeBack: 'ಸ್ವಾಗತ',
    farmerName: 'ರೈತರ ಹೆಸರು',
    preferredLanguage: 'ಆದ್ಯತೆಯ ಭಾಷೆ',
    gpsLocation: 'ಜಿಪಿಎಸ್ ಸ್ಥಳ (ಅಕ್ಷಾಂಶ/ರೇಖಾಂಶ)',
    detectLocation: 'ಪ್ರಸ್ತುತ ಸ್ಥಳ ಪಡೆಯಿರಿ',
    createProfile: 'ಹೊಸ ರೈತರ ಪ್ರೊಫೈಲ್ ಸೇರಿಸಿ',
    editProfile: 'ಪ್ರೊಫೈಲ್ ತಿದ್ದುಪಡಿ',
    noProfilesYet: 'ಇನ್ನೂ ಯಾವುದೇ ರೈತರ ಪ್ರೊಫೈಲ್ ಇಲ್ಲ. ಕೆಳಗೆ ಸೇರಿಸಿ!',
    quickActions: 'ತ್ವರಿತ ಸೇವೆಗಳು',
    askAiTitle: 'ಕೃಷಿ ಸಲಹೆ ಕೇಳಿ (AI)',
    askAiDesc: 'ಕನ್ನಡದಲ್ಲಿ ಧ್ವನಿ ಅಥವಾ ಪಠ್ಯದ ಮೂಲಕ ಪ್ರಶ್ನಿಸಿ',
    diseaseCheckTitle: 'ಬೆಳೆ ರೋಗ ತಪಾಸಣೆ',
    diseaseCheckDesc: 'ಎಲೆಯ ಫೋಟೋ ತೆಗೆದು ರೋಗ ಮತ್ತು ಪರಿಹಾರ ತಿಳಿಯಿರಿ',
    weatherTitle: 'ಹವಾಮಾನ ಮುನ್ಸೂಚನೆ',
    weatherDesc: 'ನಿಮ್ಮ ಸ್ಥಳದ ಮಳೆ ಹಾಗೂ ತಾಪಮಾನ ವಿವರಗಳು',
    kannadaBooksTitle: 'ಕೃಷಿ ಪುಸ್ತಕಗಳ ಆಧಾರ (RAG)',
    kannadaBooksDesc: '20 ಅಧಿಕೃತ ಕನ್ನಡ ಕೃಷಿ ಪುಸ್ತಕಗಳಿಂದ ಪರಿಶೀಲಿಸಿದ ಮಾಹಿತಿ',
    chatPlaceholder: 'ಬೆಳೆ, ರೋಗ, ಗೊಬ್ಬರ ಅಥವಾ ಹವಾಮಾನದ ಬಗ್ಗೆ ಕೇಳಿ...',
    chatSend: 'ಕೇಳಿ',
    sourcesTitle: 'ಆಧಾರ ಗ್ರಂಥಗಳ ಉಲ್ಲೇಖ (Citations)',
    sourceBook: 'ಪುಸ್ತಕ',
    page: 'ಪುಟ',
    copy: 'ನಕಲಿಸಿ',
    copied: 'ನಕಲಿಸಲಾಗಿದೆ!',
    listen: 'ಧ್ವನಿ ಆಲಿಸಿ',
    stopListening: 'ನಿಲ್ಲಿಸಿ',
    voiceInput: 'ಮಾತನಾಡಿ ಕೇಳಿ',
    micDenied: 'ಮೈಕ್ರೊಫೋನ್ ಅನುಮತಿ ಇಲ್ಲ. ಸೆಟ್ಟಿಂಗ್‌ನಲ್ಲಿ ಮೈಕ್ ಅನುಮತಿ ನೀಡಿ.',
    recordingVoice: 'ಧ್ವನಿ ರೆಕಾರ್ಡ್ ಆಗುತ್ತಿದೆ...',
    groundedDisclaimer: 'ಎಲ್ಲಾ ಉತ್ತರಗಳು ಅಧಿಕೃತ ಕೃಷಿ ಪುಸ್ತಕಗಳಿಂದಲೇ ಆಧಾರಿತವಾಗಿವೆ',
    sampleQuestion1: 'ರಾಗಿ ಬೆಳೆಯ ಬ್ಲಾಸ್ಟ್ ರೋಗ ನಿಯಂತ್ರಣ ಹೇಗೆ?',
    sampleQuestion2: 'ಜೀವಾಮೃತ ತಯಾರಿಸುವ ವಿಧಾನ ತಿಳಿಸಿ',
    sampleQuestion3: 'ಭತ್ತದ ಸುಧಾರಿತ ಶ್ರೀ (SRI) ಪದ್ಧತಿ ಎಂದರೇನು?',
    recommendationsTitle: 'ಬುದ್ಧಿವಂತ ಕೃಷಿ ಶಿಫಾರಸುಗಳು (LangGraph Agent)',
    recommendationsSubtitle: 'ಹವಾಮಾನ ಮತ್ತು ಕೃಷಿ ಪುಸ್ತಕಗಳ ಸಂಯೋಜಿತ ಸ್ವಾಯತ್ತ ಸಲಹೆ',
    generateRecommendations: 'ಶಿಫಾರಸುಗಳನ್ನು ಪಡೆಯಿರಿ',
    selectCrop: 'ಬೆಳೆ ಆಯ್ಕೆಮಾಡಿ',
    selectSoil: 'ಮಣ್ಣಿನ ವಿಧ',
    urgentAlert: 'ತುರ್ತು ಮುನ್ನೆಚ್ಚರಿಕೆ',
    highPriority: 'ಹೆಚ್ಚಿನ ಆದ್ಯತೆ',
    routineAction: 'ಸಾಮಾನ್ಯ ಕ್ರಮ',
    sourceLiterature: 'ಆಧಾರ ಗ್ರಂಥ',
    retakePhoto: 'ಮತ್ತೊಂದು ಫೋಟೋ ತೆಗೆಯಿರಿ',
    analyzeDisease: 'ರೋಗ ಪರೀಕ್ಷಿಸಿ',
    analyzing: 'ರೋಗ ಪರೀಕ್ಷಿಸಲಾಗುತ್ತಿದೆ...',
    healthStatus: 'ಬೆಳೆಯ ಆರೋಗ್ಯ ಸ್ಥಿತಿ',
    healthyPlant: 'ಆರೋಗ್ಯಕರ ಸಸ್ಯ',
    diseaseDetected: 'ರೋಗ ಪತ್ತೆಯಾಗಿದೆ',
    confidence: 'ನಿಖರತೆಯ ಪ್ರಮಾಣ',
    symptoms: 'ಕಂಡುಬಂದ ರೋಗ ಲಕ್ಷಣಗಳು',
    treatmentProtocol: 'ಹಂತ-ಹಂತದ ನಿವಾರಣಾ ಕ್ರಮಗಳು',
    organicRemedy: 'ಸಾವಯವ ಪರಿಹಾರ',
    chemicalSpray: 'ಶಿಫಾರಸು ಔಷಧ',
    culturalPractices: 'ಕ್ಷೇತ್ರ ನೈರ್ಮಲ್ಯ',
    uploadHint: 'ಕ್ಯಾಮೆರಾ ಮೂಲಕ ಎಲೆಯ ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆಯಿರಿ ಅಥವಾ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
  },
  hi: {
    appName: 'कृषि मित्र AI',
    appSubtitle: 'किसानों का डिजिटल एआई सहायक',
    navHome: 'होम',
    navChat: 'बातचीत',
    navDisease: 'रोग पहचान',
    navWeather: 'मौसम',
    navLand: 'भूमि योजना',
    navProfile: 'किसान प्रोफ़ाइल',
    login: 'लॉग इन',
    register: 'पंजीकरण',
    logout: 'लॉग आउट',
    phoneNumber: 'मोबाइल नंबर',
    password: 'पासवर्ड',
    confirmPassword: 'पासवर्ड की पुष्टि करें',
    submit: 'जमा करें',
    save: 'सहेजें',
    cancel: 'रद्द करें',
    delete: 'हटाएं',
    loading: 'कृपया प्रतीक्षा करें...',
    welcomeBack: 'स्वागत है',
    farmerName: 'किसान का नाम',
    preferredLanguage: 'पसंदीदा भाषा',
    gpsLocation: 'जीपीएस स्थान (अक्षांश/देशांतर)',
    detectLocation: 'वर्तमान स्थान प्राप्त करें',
    createProfile: 'नया किसान प्रोफाइल जोड़ें',
    editProfile: 'प्रोफ़ाइल संपादित करें',
    noProfilesYet: 'अभी तक कोई प्रोफ़ाइल नहीं है। नीचे जोड़ें!',
    quickActions: 'त्वरित सेवाएं',
    askAiTitle: 'कृषि सलाह पूछें (AI)',
    askAiDesc: 'हिंदी में बोलकर या लिखकर सवाल पूछें',
    diseaseCheckTitle: 'फसल रोग जांच',
    diseaseCheckDesc: 'पत्ती की तस्वीर खींचकर बीमारी और समाधान जानें',
    weatherTitle: 'मौसम का पूर्वानुमान',
    weatherDesc: 'आपके खेत का सटीक मौसम और वर्षा अलर्ट',
    kannadaBooksTitle: 'सत्यापित कृषि ज्ञान',
    kannadaBooksDesc: 'विश्वसनीय कृषि अनुसंधान पुस्तकों पर आधारित उत्तर',
    chatPlaceholder: 'फसल, कीट, खाद या मौसम के बारे में पूछें...',
    chatSend: 'पूछें',
    sourcesTitle: 'सत्यापित संदर्भ (Citations)',
    sourceBook: 'पुस्तक',
    page: 'पृष्ठ',
    copy: 'कॉपी करें',
    copied: 'कॉपी हो गया!',
    listen: 'सुनें',
    stopListening: 'रोकें',
    voiceInput: 'बोलकर पूछें',
    micDenied: 'माइक्रोफ़ोन की अनुमति नहीं है। सेटिंग में माइक की अनुमति दें।',
    recordingVoice: 'आवाज़ रिकॉर्ड हो रही है...',
    groundedDisclaimer: 'सभी उत्तर प्रामाणिक कृषि पुस्तकों पर आधारित हैं',
    sampleQuestion1: 'रागी ब्लास्ट रोग का नियंत्रण कैसे करें?',
    sampleQuestion2: 'जीवामृत बनाने की विधि बताएं',
    sampleQuestion3: 'धान की श्री (SRI) पद्धति क्या है?',
    recommendationsTitle: 'स्मार्ट कृषि अनुशंसाएं (LangGraph Agent)',
    recommendationsSubtitle: 'मौसम और कृषि अनुसंधान का एकीकृत स्वायत्त परामर्श',
    generateRecommendations: 'अनुशंसाएं प्राप्त करें',
    selectCrop: 'फसल चुनें',
    selectSoil: 'मिट्टी का प्रकार',
    urgentAlert: 'तत्काल चेतावनी',
    highPriority: 'उच्च प्राथमिकता',
    routineAction: 'नियमित कार्य',
    sourceLiterature: 'संदर्भ ग्रंथ',
    retakePhoto: 'दूसरी फोटो लें',
    analyzeDisease: 'रोग का विश्लेषण करें',
    analyzing: 'रोग का विश्लेषण हो रहा है...',
    healthStatus: 'फसल स्वास्थ्य स्थिति',
    healthyPlant: 'स्वस्थ पौधा',
    diseaseDetected: 'रोग का पता चला',
    confidence: 'सटीकता स्तर',
    symptoms: 'दिखाई देने वाले लक्षण',
    treatmentProtocol: 'चरणबद्ध उपचार योजना',
    organicRemedy: 'जैविक उपाय',
    chemicalSpray: 'रासायनिक छिड़काव',
    culturalPractices: 'खेत की स्वच्छता',
    uploadHint: 'पत्ती की साफ तस्वीर खींचें या गैलरी से अपलोड करें',
  },
  te: {
    appName: 'కృషి మిత్ర AI',
    appSubtitle: 'రైతులకు డిజిటల్ ఏఐ సహాయకుడు',
    navHome: 'హోమ్',
    navChat: 'చాట్',
    navDisease: 'తెగుళ్ల గుర్తింపు',
    navWeather: 'వాతావరణం',
    navLand: 'భూమి ప్రణాళిక',
    navProfile: 'రైతు ప్రొఫైల్',
    login: 'లాగిన్',
    register: 'నమోదు',
    logout: 'లాగ్ అవుట్',
    phoneNumber: 'మొబైల్ నంబర్',
    password: 'పాస్‌వర్డ్',
    confirmPassword: 'పాస్‌వర్డ్ నిర్ధారించండి',
    submit: 'సమర్పించండి',
    save: 'సేవ్ చేయండి',
    cancel: 'రద్దు చేయండి',
    delete: 'తొలగించండి',
    loading: 'దయచేసి వేచి ఉండండి...',
    welcomeBack: 'స్వాగతం',
    farmerName: 'రైతు పేరు',
    preferredLanguage: 'ప్రాధాన్య భాష',
    gpsLocation: 'జీపీఎస్ స్థానం (అక్షాంశం/రేఖాంశం)',
    detectLocation: 'ప్రస్తుత స్థానం తీసుకోండి',
    createProfile: 'కొత్త రైతు ప్రొఫైల్‌ను జోడించండి',
    editProfile: 'ప్రొఫైల్ సవరించండి',
    noProfilesYet: 'ఇంకా ప్రొఫైల్‌లు లేవు. క్రింద జోడించండి!',
    quickActions: 'త్వరిత సేవలు',
    askAiTitle: 'వ్యవసాయ సలహా అడగండి (AI)',
    askAiDesc: 'తెలుగులో మాట్లాడి లేదా టైప్ చేసి అడగండి',
    diseaseCheckTitle: 'పంట తెగుళ్ల తనిఖీ',
    diseaseCheckDesc: 'ఆకు ఫోటో తీసి తెగులు మరియు నివారణ తెలుసుకోండి',
    weatherTitle: 'వాతావరణ సూచన',
    weatherDesc: 'మీ ప్రాంతపు ఖచ్చితమైన వాతావరణ సమాచారం',
    kannadaBooksTitle: 'ప్రామాణిక వ్యవసాయ పరిజ్ఞానం',
    kannadaBooksDesc: 'ప్రామాణిక వ్యవసాయ పుస్తకాల ఆధారంగా సమాధానాలు',
    chatPlaceholder: 'పంటలు, తెగుళ్లు, ఎరువులు లేదా వాతావరణం గురించి అడగండి...',
    chatSend: 'అడగండి',
    sourcesTitle: 'ధృవీకరించబడిన మూలాలు (Citations)',
    sourceBook: 'పుస్తకం',
    page: 'పేజీ',
    copy: 'కాపీ చేయండి',
    copied: 'కాపీ చేయబడింది!',
    listen: 'వినండి',
    stopListening: 'ఆపండి',
    voiceInput: 'మాట్లాడి అడగండి',
    micDenied: 'మైక్రోఫోన్ అనుమతి లేదు. సెట్టింగ్స్‌లో మైక్ అనుమతి ఇవ్వండి.',
    recordingVoice: 'రికార్డ్ అవుతోంది...',
    groundedDisclaimer: 'అన్ని సమాధానాలు ప్రామాణిక వ్యవసాయ పుస్తకాల ఆధారంగా ఉంటాయి',
    sampleQuestion1: 'రాగి పంటలో అగ్గితెగులు నివారణ ఎలా?',
    sampleQuestion2: 'జీవామృతం తయారీ విధానం తెలపండి',
    sampleQuestion3: 'వరి సాగులో శ్రీ (SRI) పద్ధతి అంటే ఏమిటి?',
    recommendationsTitle: 'స్మార్ట్ వ్యవసాయ సలహాలు (LangGraph Agent)',
    recommendationsSubtitle: 'వాతావరణం మరియు పరిశోధన పుస్తకాల ఆధారిత విశ్లేషణ',
    generateRecommendations: 'సిఫార్సులను పొందండి',
    selectCrop: 'పంటను ఎంచుకోండి',
    selectSoil: 'నేల రకం',
    urgentAlert: 'అత్యవసర హెచ్చరిక',
    highPriority: 'అధిక ప్రాధాన్యత',
    routineAction: 'సాధారణ చర్య',
    sourceLiterature: 'మూల గ్రంథం',
    retakePhoto: 'మరొక ఫోటో తీయండి',
    analyzeDisease: 'తెగులును విశ్లేషించండి',
    analyzing: 'విశ్లేషిస్తోంది...',
    healthStatus: 'పంట ఆరోగ్య స్థితి',
    healthyPlant: 'ఆరోగ్యకరమైన మొక్క',
    diseaseDetected: 'తెగులు గుర్తించబడింది',
    confidence: 'ఖచ్చితత్వం',
    symptoms: 'గుర్తించిన లక్షణాలు',
    treatmentProtocol: 'నివారణ చర్యలు',
    organicRemedy: 'సేంద్రీయ నివారణ',
    chemicalSpray: 'రసాయన మందులు',
    culturalPractices: 'పరిశుభ్రత చర్యలు',
    uploadHint: 'ఆకు స్పష్టమైన ఫోటో తీయండి లేదా అప్‌లోడ్ చేయండి',
  },
  en: {
    appName: 'KrishiMitra AI',
    appSubtitle: 'Multilingual Intelligent Assistant for Farmers',
    navHome: 'Home',
    navChat: 'Ask AI',
    navDisease: 'Disease Scanner',
    navWeather: 'Weather',
    navLand: 'Land Planner',
    navProfile: 'Farmer Profile',
    login: 'Sign In',
    register: 'Sign Up',
    logout: 'Sign Out',
    phoneNumber: 'Mobile Phone Number',
    password: 'Password',
    confirmPassword: 'Confirm Password',
    submit: 'Submit',
    save: 'Save Profile',
    cancel: 'Cancel',
    delete: 'Delete',
    loading: 'Loading, please wait...',
    welcomeBack: 'Welcome back',
    farmerName: 'Farmer Name',
    preferredLanguage: 'Preferred Language',
    gpsLocation: 'GPS Location (Lat / Lon)',
    detectLocation: 'Get Current Location',
    createProfile: 'Register New Farmer Profile',
    editProfile: 'Edit Farmer Profile',
    noProfilesYet: 'No farmer profiles recorded yet. Create one below!',
    quickActions: 'Smart Farming Services',
    askAiTitle: 'Ask Farming Advisory (AI)',
    askAiDesc: 'Type or speak in Kannada, Telugu, Hindi, or English',
    diseaseCheckTitle: 'Crop Disease Scanner',
    diseaseCheckDesc: 'Capture leaf photo to identify disease & treatment',
    weatherTitle: 'Hyperlocal Weather',
    weatherDesc: '7-day forecast & adverse weather warnings',
    kannadaBooksTitle: 'RAG Knowledge Grounding',
    kannadaBooksDesc: 'Verified citations from 20 authoritative Kannada agri books',
    chatPlaceholder: 'Ask about crops, diseases, fertilizers or weather...',
    chatSend: 'Ask AI',
    sourcesTitle: 'Verified Book Citations',
    sourceBook: 'Book',
    page: 'Page',
    copy: 'Copy Answer',
    copied: 'Copied!',
    listen: 'Listen',
    stopListening: 'Stop Audio',
    voiceInput: 'Speak Question',
    micDenied: 'Microphone permission is off. Please allow the microphone in Settings.',
    recordingVoice: 'Recording speech...',
    groundedDisclaimer: 'Strictly grounded in university & state agriculture literature',
    sampleQuestion1: 'How to control Ragi blast disease effectively?',
    sampleQuestion2: 'How to prepare organic Jeevamrutha fertilizer?',
    sampleQuestion3: 'What is the SRI method for paddy cultivation?',
    recommendationsTitle: 'Autonomous Farm Advisory (LangGraph Agent)',
    recommendationsSubtitle: 'Multi-tool agent fusing real-time weather risks with verified agri books',
    generateRecommendations: 'Generate Smart Advisory',
    selectCrop: 'Select Crop',
    selectSoil: 'Soil Type',
    urgentAlert: 'Urgent Weather Alert',
    highPriority: 'High Priority Action',
    routineAction: 'Routine Field Care',
    sourceLiterature: 'Source Literature',
    retakePhoto: 'Retake Photo',
    analyzeDisease: 'Analyze Leaf Disease',
    analyzing: 'Diagnosing Disease...',
    healthStatus: 'Crop Health Status',
    healthyPlant: 'Healthy Crop Foliage',
    diseaseDetected: 'Pathology Detected',
    confidence: 'AI Match Confidence',
    symptoms: 'Observed Visual Symptoms',
    treatmentProtocol: 'Step-by-Step Treatment Protocol',
    organicRemedy: 'Organic Remedy',
    chemicalSpray: 'Fungicide Spray',
    culturalPractices: 'Field Sanitation',
    uploadHint: 'Tap to capture leaf photo with camera or choose from gallery',
  },
};
