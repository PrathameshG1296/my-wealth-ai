export type LanguageCode = "hi" | "mr" | "en";

export const LANGUAGE_LABELS: Record<LanguageCode, string> = {
  hi: "हिंदी (Hindi)",
  mr: "मराठी (Marathi)",
  en: "English",
};

export interface NavSectionMeta {
  id: SectionId;
  group: "core" | "markets" | "intelligence" | "tools" | "system";
}

export type SectionId =
  | "home"
  | "my_wealth"
  | "profile"
  | "stocks"
  | "mutual_funds"
  | "sip_manager"
  | "portfolio"
  | "ai_research"
  | "risk_protection"
  | "future_planner"
  | "market_intelligence"
  | "fraud_center"
  | "ai_expert_room"
  | "paper_trading"
  | "education"
  | "reports"
  | "notifications"
  | "security"
  | "language";

export const ALL_SECTIONS: NavSectionMeta[] = [
  { id: "home", group: "core" },
  { id: "my_wealth", group: "core" },
  { id: "profile", group: "core" },
  { id: "stocks", group: "markets" },
  { id: "mutual_funds", group: "markets" },
  { id: "sip_manager", group: "markets" },
  { id: "portfolio", group: "markets" },
  { id: "ai_research", group: "intelligence" },
  { id: "risk_protection", group: "intelligence" },
  { id: "future_planner", group: "intelligence" },
  { id: "market_intelligence", group: "intelligence" },
  { id: "fraud_center", group: "intelligence" },
  { id: "ai_expert_room", group: "intelligence" },
  { id: "paper_trading", group: "tools" },
  { id: "education", group: "tools" },
  { id: "reports", group: "tools" },
  { id: "notifications", group: "system" },
  { id: "security", group: "system" },
  { id: "language", group: "system" },
];

export const TRANSLATIONS: Record<LanguageCode, {
  appName: string;
  tagline: string;
  chooseLanguageTitle: string;
  chooseLanguageSubtitle: string;
  continueBtn: string;
  ownerSetupTitle: string;
  ownerSetupSubtitle: string;
  noPublicSignupNote: string;
  fullName: string;
  email: string;
  password: string;
  pin6Digit: string;
  createVaultBtn: string;
  recoveryCodesTitle: string;
  recoveryCodesWarn: string;
  savedCodesBtn: string;
  loginTitle: string;
  signInBtn: string;
  forgotPasswordBtn: string;
  recoverTitle: string;
  recoveryCodeLabel: string;
  newPasswordLabel: string;
  resetPasswordBtn: string;
  backToLoginBtn: string;
  pinLockTitle: string;
  pinLockSubtitle: string;
  unlockPinBtn: string;
  unlockBioBtn: string;
  lockNowBtn: string;
  logoutBtn: string;
  voiceAskBtn: string;
  speakBtn: string;
  stopSpeakBtn: string;
  saveBtn: string;
  addBtn: string;
  deleteBtn: string;
  calculateBtn: string;
  evaluateBtn: string;
  exportDataBtn: string;
  disclaimerBanner: string;
  demoBadge: string;
  liveBadge: string;
  unavailableBadge: string;
  actualLabel: string;
  estimateLabel: string;
  nav: Record<SectionId, string>;
  onboardingSteps: { title: string; desc: string }[];
  quickPrompts: string[];
}> = {
  hi: {
    appName: "MY WEALTH AI",
    tagline: "PERSONAL FINANCIAL INTELLIGENCE SYSTEM",
    chooseLanguageTitle: "अपनी भाषा चुनें / भाषा निवडा / Choose Language",
    chooseLanguageSubtitle: "आप किसी भी समय सेटिंग्स से भाषा बदल सकते हैं। सभी गणना और AI उत्तर इसी भाषा में मिलेंगे।",
    continueBtn: "आगे बढ़ें",
    ownerSetupTitle: "निजी मालिक वॉल्ट सेटअप (केवल एक मालिक)",
    ownerSetupSubtitle: "यह आपका निजी वित्तीय कमांड सेंटर है। एक बार मालिक पंजीकृत होने के बाद कोई भी दूसरा व्यक्ति साइन अप नहीं कर सकता।",
    noPublicSignupNote: "सार्वजनिक साइनअप स्थायी रूप से बंद रहेगा। कोई छिपा हुआ एडमिन खाता नहीं।",
    fullName: "पूरा नाम",
    email: "ईमेल पता",
    password: "मजबूत पासवर्ड (कम से कम 10 अक्षर, बड़ा/छोटा/अंक/चिह्न)",
    pin6Digit: "6 अंकों का सुरक्षा PIN (जैसे 492718)",
    createVaultBtn: "मेरा निजी वॉल्ट बनाएं",
    recoveryCodesTitle: "महत्वपूर्ण: अपने 6 एक-बार रिकवरी कोड सुरक्षित लिख लें",
    recoveryCodesWarn: "ये कोड केवल अभी दिखाई दे रहे हैं। पासवर्ड भूलने पर यही कोड काम आएंगे।",
    savedCodesBtn: "मैंने कोड सुरक्षित लिख लिए हैं — डैशबोर्ड खोलें",
    loginTitle: "निजी वॉल्ट लॉगिन",
    signInBtn: "वॉल्ट अनलॉक करें",
    forgotPasswordBtn: "पासवर्ड भूल गए? रिकवरी कोड से रीसेट करें",
    recoverTitle: "रिकवरी कोड से पासवर्ड रीसेट",
    recoveryCodeLabel: "एक-बार का रिकवरी कोड (MWA-XXXX-XXXX)",
    newPasswordLabel: "नया मजबूत पासवर्ड",
    resetPasswordBtn: "पासवर्ड रीसेट करें",
    backToLoginBtn: "लॉगिन पर वापस जाएं",
    pinLockTitle: "वॉल्ट लॉक है",
    pinLockSubtitle: "आगे बढ़ने के लिए अपना 6 अंकों का PIN या फिंगरप्रिंट/फेस आईडी उपयोग करें।",
    unlockPinBtn: "PIN से अनलॉक करें",
    unlockBioBtn: "फिंगरप्रिंट / Face ID से अनलॉक करें",
    lockNowBtn: "लॉक करें",
    logoutBtn: "लॉगआउट",
    voiceAskBtn: "बोलकर पूछें",
    speakBtn: "सुनें",
    stopSpeakBtn: "बंद करें",
    saveBtn: "सहेजें",
    addBtn: "जोड़ें",
    deleteBtn: "हटाएं",
    calculateBtn: "गणना करें",
    evaluateBtn: "10 AI एजेंट्स से जांचें",
    exportDataBtn: "मेरा डेटा डाउनलोड करें (JSON)",
    disclaimerBanner: "सुरक्षा नियम: यहाँ कभी भी गारंटीड रिटर्न का वादा नहीं किया जाता और न ही कोई असली ऑटो-ट्रेड होता है।",
    demoBadge: "शैक्षिक संदर्भ डेटा (लाइव नहीं)",
    liveBadge: "लाइव सत्यापित डेटा",
    unavailableBadge: "डेटा उपलब्ध नहीं (अनुमान नहीं लगाया गया)",
    actualLabel: "वास्तविक दर्ज मान",
    estimateLabel: "अनुमानित गणितीय प्रक्षेपण",
    nav: {
      home: "होम डैशबोर्ड",
      my_wealth: "मेरी कुल संपत्ति",
      profile: "मेरी वित्तीय प्रोफ़ाइल",
      stocks: "शेयर बाजार",
      mutual_funds: "म्यूचुअल फंड",
      sip_manager: "SIP प्रबंधक",
      portfolio: "मेरा पोर्टफोलियो",
      ai_research: "AI रिसर्च सहायक",
      risk_protection: "जोखिम सुरक्षा केंद्र",
      future_planner: "भविष्य संपत्ति योजना",
      market_intelligence: "मार्केट इंटेलिजेंस",
      fraud_center: "धोखाधड़ी रोकथाम केंद्र",
      ai_expert_room: "AI विशेषज्ञ कक्ष (10 एजेंट)",
      paper_trading: "पेपर ट्रेडिंग (अभ्यास)",
      education: "वित्तीय शिक्षा",
      reports: "रिपोर्ट्स",
      notifications: "सूचनाएं",
      security: "सुरक्षा सेटिंग्स",
      language: "भाषा सेटिंग्स",
    },
    onboardingSteps: [
      { title: "1. सुरक्षा वॉल्ट तैयार", desc: "आपका डेटा पासवर्ड, 6-अंकीय PIN और एन्क्रिप्शन से सुरक्षित है।" },
      { title: "2. सरल भाषा में सीखें", desc: "आपको गणित या अकाउंटिंग आने की जरूरत नहीं—सिस्टम हर ₹ की गणना खुद करेगा।" },
      { title: "3. इमरजेंसी फंड पहले", desc: "पहले 6 महीने का सुरक्षित फंड बनाएं, फिर SIP या निवेश की शुरुआत करें।" },
    ],
    quickPrompts: [
      "What is SIP?",
      "Should I invest today?",
      "How much money can I save?",
      "Why is this stock falling?",
    ],
  },
  mr: {
    appName: "MY WEALTH AI",
    tagline: "PERSONAL FINANCIAL INTELLIGENCE SYSTEM",
    chooseLanguageTitle: "भाषा निवडा / अपनी भाषा चुनें / Choose Language",
    chooseLanguageSubtitle: "तुम्ही कधीही सेटिंग्जमधून भाषा बदलू शकता. सर्व हिशोब आणि AI उत्तरे निवडलेल्या भाषेत मिळतील.",
    continueBtn: "पुढे जा",
    ownerSetupTitle: "खाजगी मालक व्हॉल्ट सेटअप (फक्त एक मालक)",
    ownerSetupSubtitle: "हे तुमचे खाजगी आर्थिक कमांड सेंटर आहे. एकदा मालक नोंदणी झाल्यावर इतर कोणीही साइन अप करू शकत नाही.",
    noPublicSignupNote: "सार्वजनिक साइनअप कायमचे बंद असेल. कोणतेही छुपे अ‍ॅडमिन खाते नाही.",
    fullName: "पूर्ण नाव",
    email: "ईमेल पत्ता",
    password: "मजबूत पासवर्ड (किमान 10 अक्षरे, मोठे/लहान/अंक/चिन्ह)",
    pin6Digit: "6 अंकी सुरक्षा PIN (उदा. 492718)",
    createVaultBtn: "माझा खाजगी व्हॉल्ट तयार करा",
    recoveryCodesTitle: "महत्त्वाचे: तुमचे 6 एक-वेळचे रिकव्हरी कोड जतन करा",
    recoveryCodesWarn: "हे कोड फक्त एकदाच दिसत आहेत. पासवर्ड विसरल्यास हे कोड उपयोगी पडतील.",
    savedCodesBtn: "मी कोड जतन केले आहेत — डॅशबोर्ड उघडा",
    loginTitle: "खाजगी व्हॉल्ट लॉगिन",
    signInBtn: "व्हॉल्ट उघडा",
    forgotPasswordBtn: "पासवर्ड विसरलात? रिकव्हरी कोडने बदला",
    recoverTitle: "रिकव्हरी कोडद्वारे पासवर्ड रीसेट",
    recoveryCodeLabel: "एक-वेळचा रिकव्हरी कोड (MWA-XXXX-XXXX)",
    newPasswordLabel: "नवीन मजबूत पासवर्ड",
    resetPasswordBtn: "पासवर्ड बदला",
    backToLoginBtn: "लॉगिनवर परत जा",
    pinLockTitle: "व्हॉल्ट लॉक आहे",
    pinLockSubtitle: "पुढे जाण्यासाठी तुमचा 6 अंकी PIN किंवा फिंगरप्रिंट/Face ID वापरा.",
    unlockPinBtn: "PIN ने अनलॉक करा",
    unlockBioBtn: "फिंगरप्रिंट / Face ID ने अनलॉक करा",
    lockNowBtn: "लॉक करा",
    logoutBtn: "बाहेर पडा",
    voiceAskBtn: "बोलून विचारा",
    speakBtn: "ऐका",
    stopSpeakBtn: "थांबवा",
    saveBtn: "जतन करा",
    addBtn: "जोडा",
    deleteBtn: "काढून टाका",
    calculateBtn: "मोजणी करा",
    evaluateBtn: "10 AI तज्ञांकडून तपासा",
    exportDataBtn: "माझा डेटा डाउनलोड करा (JSON)",
    disclaimerBanner: "सुरक्षा नियम: येथे कधीही खात्रीशीर परताव्याची हमी दिली जात नाही आणि कोणताही खरा ऑटो-ट्रेड केला जात नाही.",
    demoBadge: "शैक्षणिक संदर्भ डेटा (लाइव्ह नाही)",
    liveBadge: "लाइव्ह सत्यापित डेटा",
    unavailableBadge: "डेटा उपलब्ध नाही (अंदाज लावलेला नाही)",
    actualLabel: "प्रत्यक्ष नोंदवलेले मूल्य",
    estimateLabel: "अंदाजित गणितीय प्रक्षेपण",
    nav: {
      home: "होम डॅशबोर्ड",
      my_wealth: "माझी एकूण संपत्ती",
      profile: "माझे आर्थिक प्रोफाइल",
      stocks: "शेअर बाजार",
      mutual_funds: "म्युच्युअल फंड",
      sip_manager: "SIP व्यवस्थापक",
      portfolio: "माझा पोर्टफोलिओ",
      ai_research: "AI संशोधन सहाय्यक",
      risk_protection: "जोखीम सुरक्षा केंद्र",
      future_planner: "भविष्य संपत्ती नियोजन",
      market_intelligence: "मार्केट इंटेलिजन्स",
      fraud_center: "फसवणूक प्रतिबंध केंद्र",
      ai_expert_room: "AI तज्ञ कक्ष (10 एजंट)",
      paper_trading: "पेपर ट्रेडिंग (सराव)",
      education: "आर्थिक शिक्षण",
      reports: "अहवाल (Reports)",
      notifications: "सूचना",
      security: "सुरक्षा सेटिंग्ज",
      language: "भाषा सेटिंग्ज",
    },
    onboardingSteps: [
      { title: "1. सुरक्षित खाजगी व्हॉल्ट", desc: "तुमचा डेटा पासवर्ड, 6-अंकी PIN आणि एन्क्रिप्शनने सुरक्षित आहे." },
      { title: "2. सोप्या भाषेत मार्गदर्शन", desc: "गणित किंवा अकाउंटिंग येण्याची गरज नाही—प्रणाली सर्व ₹ हिशोब स्वतः करते." },
      { title: "3. आपत्कालीन निधी प्रथम", desc: "आधी 6 महिन्यांचा सुरक्षित निधी तयार करा, मगच SIP किंवा गुंतवणूक सुरू करा." },
    ],
    quickPrompts: [
      "What is SIP?",
      "Should I invest today?",
      "How much money can I save?",
      "Explain this financial report in Marathi.",
    ],
  },
  en: {
    appName: "MY WEALTH AI",
    tagline: "PERSONAL FINANCIAL INTELLIGENCE SYSTEM",
    chooseLanguageTitle: "Choose Language / अपनी भाषा चुनें / भाषा निवडा",
    chooseLanguageSubtitle: "You can switch languages anytime in Settings. Every calculation and AI explanation uses your selected language.",
    continueBtn: "Continue",
    ownerSetupTitle: "Private Owner Vault Setup (Single Owner Only)",
    ownerSetupSubtitle: "This is your personal financial command center. Once registered, public signup is permanently locked.",
    noPublicSignupNote: "No public signup. No hidden admin account or backdoor.",
    fullName: "Full Name",
    email: "Email Address",
    password: "Strong Password (min 10 chars, upper/lower/digit/symbol)",
    pin6Digit: "6-Digit App PIN (e.g. 492718)",
    createVaultBtn: "Create My Private Vault",
    recoveryCodesTitle: "IMPORTANT: Save Your 6 One-Time Recovery Codes Offline",
    recoveryCodesWarn: "These codes are shown only once. You will need them if you ever forget your password.",
    savedCodesBtn: "I Saved My Recovery Codes — Enter Command Center",
    loginTitle: "Private Owner Sign In",
    signInBtn: "Sign In to Vault",
    forgotPasswordBtn: "Forgot password? Reset with Recovery Code",
    recoverTitle: "Reset Password via Recovery Code",
    recoveryCodeLabel: "One-Time Recovery Code (MWA-XXXX-XXXX)",
    newPasswordLabel: "New Strong Password",
    resetPasswordBtn: "Reset Password",
    backToLoginBtn: "Back to Sign In",
    pinLockTitle: "Vault Locked",
    pinLockSubtitle: "Enter your 6-digit PIN or use Fingerprint / Face ID to unlock.",
    unlockPinBtn: "Unlock with PIN",
    unlockBioBtn: "Unlock with Fingerprint / Face ID",
    lockNowBtn: "Lock App",
    logoutBtn: "Sign Out",
    voiceAskBtn: "Ask by Voice",
    speakBtn: "Listen",
    stopSpeakBtn: "Stop",
    saveBtn: "Save",
    addBtn: "Add",
    deleteBtn: "Remove",
    calculateBtn: "Calculate",
    evaluateBtn: "Evaluate with 10 AI Agents",
    exportDataBtn: "Export My Vault Data (JSON)",
    disclaimerBanner: "Safety Guardrail: Never promises guaranteed returns or zero loss. Never executes real financial trades.",
    demoBadge: "Educational Reference Data (Not Live)",
    liveBadge: "Live Verified Data",
    unavailableBadge: "Data Unavailable (No Synthetic Values)",
    actualLabel: "Actual Recorded Value",
    estimateLabel: "Estimated Mathematical Projection",
    nav: {
      home: "Home Dashboard",
      my_wealth: "My Wealth",
      profile: "My Financial Profile",
      stocks: "Stock Market",
      mutual_funds: "Mutual Funds",
      sip_manager: "SIP Manager",
      portfolio: "Portfolio",
      ai_research: "AI Research",
      risk_protection: "Risk Protection Center",
      future_planner: "Future Wealth Planner",
      market_intelligence: "Market Intelligence",
      fraud_center: "Fraud Detection Center",
      ai_expert_room: "AI Expert Room",
      paper_trading: "Paper Trading",
      education: "Financial Education",
      reports: "Reports",
      notifications: "Notifications",
      security: "Security Settings",
      language: "Language Settings",
    },
    onboardingSteps: [
      { title: "1. Private Security Vault", desc: "Protected by strong password hashing, 6-digit PIN, and server-side encryption." },
      { title: "2. Zero Math Required", desc: "All SIP, tax, inflation, and goal calculations run automatically in Indian Rupees (₹)." },
      { title: "3. Safety Before Returns", desc: "Build your 6-month emergency buffer first before taking equity market risk." },
    ],
    quickPrompts: [
      "What is SIP?",
      "Should I invest today?",
      "How much money can I save?",
      "Why is this stock falling?",
    ],
  },
};
