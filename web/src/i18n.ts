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
