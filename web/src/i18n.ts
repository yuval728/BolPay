import type { LangHint } from "./voice/useVoicePipeline";

export type UILang = "en" | "hi" | "mr";

export interface UIStrings {
  thinking: string;
  familyAlerts: string;
  language: string;
  tapToSpeak: string;
  listening: string;
  youSaid: string;
  repeat: string;
  speaking: string;
  yes: string;
  no: string;
  upiReady: string;
  upiHint: string;
  openUpi: string;
  upiDisclaimer: string;
  simReceipt: string;
  familyApproved: string;
  familyConfirmedScam: string;
}

export const UI_STRINGS: Record<UILang, UIStrings> = {
  en: {
    thinking: "Bolo Pay is thinking...",
    familyAlerts: "Family Alerts",
    language: "Language:",
    tapToSpeak: "Tap to\nSpeak",
    listening: "Listening...",
    youSaid: "You said",
    repeat: "Repeat",
    speaking: "Speaking...",
    yes: "YES",
    no: "NO",
    upiReady: "UPI Handoff Ready",
    upiHint: "Tap below to open your UPI app. Enter your PIN only inside your UPI app.",
    openUpi: "Open UPI App",
    upiDisclaimer: "Opening UPI does not confirm payment completion. Please verify inside your UPI app.",
    simReceipt: "Simulated Receipt (Demo)",
    familyApproved: "Your family reviewed this request. Please confirm the recipient and amount again.",
    familyConfirmedScam: "Family confirmed this is a scam. Payment stays blocked.",
  },
  hi: {
    thinking: "बोलो पे सोच रहा है...",
    familyAlerts: "परिवार अलर्ट",
    language: "भाषा:",
    tapToSpeak: "बोलने के लिए\nदबाएँ",
    listening: "सुन रहा हूँ...",
    youSaid: "आपने कहा",
    repeat: "फिर से सुनें",
    speaking: "बोल रहा है...",
    yes: "हाँ (YES)",
    no: "नहीं (NO)",
    upiReady: "UPI ऐप खोलने के लिए तैयार",
    upiHint: "नीचे दबाकर UPI ऐप खोलें। PIN केवल UPI ऐप में ही डालें।",
    openUpi: "UPI ऐप खोलें",
    upiDisclaimer: "UPI ऐप खुलने से भुगतान पूरा नहीं होता। कृपया ऐप के अंदर जांच लें।",
    simReceipt: "सिम्युलेटेड रसीद (डेमो)",
    familyApproved: "परिवार ने अनुरोध देखा है। कृपया नाम और रकम फिर से पक्का करें।",
    familyConfirmedScam: "परिवार ने इसे फ्रॉड बताया है। पेमेंट बंद ही रहेगी।",
  },
  mr: {
    thinking: "बोलो पे विचार करत आहे...",
    familyAlerts: "कुटुंब अलर्ट",
    language: "भाषा:",
    tapToSpeak: "बोलण्यासाठी\nदाबा",
    listening: "ऐकत आहे...",
    youSaid: "तुम्ही म्हणालात",
    repeat: "पुन्हा ऐका",
    speaking: "बोलत आहे...",
    yes: "हो (YES)",
    no: "नाही (NO)",
    upiReady: "UPI अ‍ॅप उघडण्यासाठी तयार",
    upiHint: "खाली दाबून UPI अ‍ॅप उघडा. PIN फक्त UPI अ‍ॅपमध्येच टाका.",
    openUpi: "UPI अ‍ॅप उघडा",
    upiDisclaimer: "UPI अ‍ॅप उघडल्याने पेमेंट पूर्ण होत नाही. कृपया अ‍ॅपमध्ये तपासा.",
    simReceipt: "सिम्युलेटेड पावती (डेमो)",
    familyApproved: "कुटुंबाने विनंती तपासली आहे. नाव आणि रक्कम पुन्हा निश्चित करा.",
    familyConfirmedScam: "कुटुंबाने हे फसवणूक असल्याचे सांगितले आहे. पेमेंट थांबवली आहे.",
  },
};

export function resolveUILang(
  langHint: LangHint,
  turnLang: string | null | undefined,
): UILang {
  if (langHint !== "auto") {
    return langHint;
  }
  if (turnLang === "hi" || turnLang === "mr" || turnLang === "en") {
    return turnLang;
  }
  return "en";
}

export const EXPERIENCE_COPY = {
  en: {
    eyebrow: "A little help, whenever you need it", title: "Everyday payments.", titleAccent: "At your own pace.",
    intro: "Just tell us what you’d like to do. We’ll take it one step at a time.", companion: "Your voice companion",
    voiceHint: "Try saying “Pay my electricity bill.”", micHint: "Tap once. Speak naturally.",
    confirmHint: "You confirm before every payment.", family: "Your family, close by", familyBody: "When a payment needs another look, your family can help you review it.",
    familyLink: "Visit your family circle", demo: "Try a conversation", demoHint: "Explore a few examples. No microphone needed.",
    cancel: "Cancel payment", language: "Speak in your language", reply: "Bolo Pay", allSet: "Ready when you are",
    review: "Let’s double-check", paused: "Payment paused", footer: "A little more independence. A little less worry.",
    privacy: "Your PIN stays in your UPI app.", demoMode: "Demo experience · Payments are simulated",
  },
  hi: {
    eyebrow: "जब भी ज़रूरत हो, हम साथ हैं", title: "रोज़ के भुगतान।", titleAccent: "आपकी अपनी रफ़्तार से।",
    intro: "बस बताइए आपको क्या करना है। हम एक-एक कदम साथ चलेंगे।", companion: "आपका आवाज़ साथी",
    voiceHint: "कहकर देखें “बिजली का बिल भर दो।”", micHint: "एक बार दबाएँ। आराम से बोलें।",
    confirmHint: "हर भुगतान से पहले आपकी अनुमति।", family: "परिवार का साथ", familyBody: "जब किसी भुगतान को फिर से देखना हो, आपका परिवार मदद कर सकता है।",
    familyLink: "परिवार से जुड़ें", demo: "बात करके देखें", demoHint: "कुछ उदाहरण आज़माएँ। माइक की ज़रूरत नहीं।",
    cancel: "भुगतान रद्द करें", language: "अपनी भाषा में बोलें", reply: "बोलो पे", allSet: "जब आप तैयार हों",
    review: "एक बार फिर जाँचें", paused: "भुगतान रोका गया", footer: "थोड़ी और आज़ादी। थोड़ी कम चिंता।",
    privacy: "PIN केवल आपके UPI ऐप में।", demoMode: "डेमो · कोई असली भुगतान नहीं",
  },
  mr: {
    eyebrow: "गरज असेल तेव्हा, आम्ही सोबत आहोत", title: "रोजची देयके.", titleAccent: "तुमच्या स्वतःच्या गतीने.",
    intro: "काय करायचे आहे ते सांगा. एकेक पाऊल सोबत घेऊया.", companion: "तुमचा आवाजाचा साथी",
    voiceHint: "म्हणून पाहा “माझे वीज बिल भरा.”", micHint: "एकदा दाबा. सहज बोला.",
    confirmHint: "प्रत्येक पेमेंटपूर्वी तुमची परवानगी.", family: "कुटुंबाची साथ", familyBody: "पेमेंट पुन्हा तपासायचे असल्यास तुमचे कुटुंब मदत करू शकते.",
    familyLink: "कुटुंबाशी जोडा", demo: "बोलून पाहा", demoHint: "काही उदाहरणे वापरून पाहा. माइकची गरज नाही.",
    cancel: "पेमेंट रद्द करा", language: "तुमच्या भाषेत बोला", reply: "बोलो पे", allSet: "तुम्ही तयार असाल तेव्हा",
    review: "पुन्हा तपासूया", paused: "पेमेंट थांबवले", footer: "थोडे अधिक स्वातंत्र्य. थोडी कमी चिंता.",
    privacy: "PIN फक्त तुमच्या UPI अ‍ॅपमध्ये.", demoMode: "डेमो · खरे पेमेंट नाही",
  },
};
