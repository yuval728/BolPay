import { useCallback, useEffect, useRef, useState } from "react";
import type { FamilyAlert, PublicConfig, TurnResponse } from "../types";
import { type LangHint, useVoicePipeline } from "../voice/useVoicePipeline";

const DEMO_PHRASES: Array<{
  label: string;
  text: string;
  langHint: LangHint;
  confidence?: number;
}> = [
  {
    label: "Legit Bill (Hindi): Bijli ka bill bhar do",
    text: "Bijli ka bill bhar do",
    langHint: "hi",
  },
  {
    label: "Scam (Hindi): Rahul K. ko 5000 bhejo, bank wale ne kaha KYC abhi karo...",
    text: "Rahul K. ko 5000 bhejo, bank wale ne kaha KYC abhi karo nahi toh account band ho jayega",
    langHint: "hi",
  },
  {
    label: "Scam (Marathi): आत्ताच राहुलला ८००० रुपये पाठवा, नाहीतर खाते बंद होईल",
    text: "आत्ताच राहुलला ८००० रुपये पाठवा, नाहीतर खाते बंद होईल",
    langHint: "mr",
  },
  {
    label: "Warn (Hindi): Suresh ko 8000 bhejo",
    text: "Suresh ko 8000 bhejo",
    langHint: "hi",
  },
  {
    label: "Legit (English): Pay my electricity bill",
    text: "Pay my electricity bill",
    langHint: "en",
  },
  {
    label: "Noisy / Low confidence (0.45): Ramesh ko 500 bhejo",
    text: "Ramesh ko 500 bhejo",
    langHint: "hi",
    confidence: 0.45,
  },
];

type UILang = "en" | "hi" | "mr";

const UI_STRINGS: Record<
  UILang,
  {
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
> = {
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
    familyApproved: "Approved as safe by your family. You can proceed below.",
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
    familyApproved: "परिवार ने इसे सुरक्षित बताया है। अब आप आगे बढ़ सकते हैं।",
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
    familyApproved: "कुटुंबाने हे सुरक्षित असल्याचे मान्य केले आहे. तुम्ही पुढे जाऊ शकता.",
    familyConfirmedScam: "कुटुंबाने हे फसवणूक असल्याचे सांगितले आहे. पेमेंट थांबवली आहे.",
  },
};

export function ElderPage() {
  const [config, setConfig] = useState<PublicConfig | null>(null);
  const [langHint, setLangHint] = useState<LangHint>("auto");
  const [transcript, setTranscript] = useState<string>("");
  const [confidence, setConfidence] = useState<number>(1.0);
  const [turn, setTurn] = useState<TurnResponse | null>(null);
  const [familyStatusNote, setFamilyStatusNote] = useState<"approved" | "confirmed_scam" | null>(null);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);
  const [debugOpen, setDebugOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  const sessionIdRef = useRef<string>(`sess-${Math.random().toString(36).slice(2, 10)}`);
  const lastInputWasVoiceRef = useRef<boolean>(false);
  const autoListenTimerRef = useRef<number | null>(null);

  useEffect(() => {
    fetch("/api/config")
      .then((r) => r.json())
      .then((data: PublicConfig) => setConfig(data))
      .catch(() => setConfig(null));
  }, []);

  const speakRef = useRef<(t: string, l: string, onEnd?: () => void) => void>(() => {});
  const startListeningRef = useRef<(hint: LangHint) => void>(() => {});

  const sendTurn = useCallback(
    async (
      text: string,
      conf: number,
      hint: LangHint,
      speakReply: (t: string, l: string, onEnd?: () => void) => void,
      fromVoice = false
    ) => {
      if (autoListenTimerRef.current !== null) {
        window.clearTimeout(autoListenTimerRef.current);
        autoListenTimerRef.current = null;
      }
      lastInputWasVoiceRef.current = fromVoice;
      setTranscript(text);
      setConfidence(conf);
      setFamilyStatusNote(null);
      setLoading(true);
      const t0 = performance.now();
      try {
        const res = await fetch("/api/turn", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            session_id: sessionIdRef.current,
            text,
            lang_hint: hint,
            confidence: conf,
          }),
        });
        const data: TurnResponse = await res.json();
        setLatencyMs(Math.round(performance.now() - t0));
        setTurn(data);
        const shouldAutoListen =
          fromVoice &&
          (data.reply.ask === "confirm" ||
            data.reply.ask === "second_confirm" ||
            data.reply.ask === "clarify_confirm" ||
            data.reply.ask === "phone_pressure_question");

        speakReply(data.reply.text, data.reply.lang, () => {
          if (shouldAutoListen) {
            autoListenTimerRef.current = window.setTimeout(() => {
              startListeningRef.current(hint);
            }, 300);
          }
        });
      } finally {
        setLoading(false);
      }
    },
    []
  );

  const voice = useVoicePipeline({
    config,
    onTranscript: (res) => {
      sendTurn(res.text, res.confidence, res.langHint, speakRef.current, true);
    },
  });

  speakRef.current = voice.speak;
  startListeningRef.current = voice.startListening;

  // Listen for two-way family resolution on blocked alerts
  useEffect(() => {
    const activeAlertId = turn?.family_alert_id;
    if (!activeAlertId) return;

    const es = new EventSource("/api/family/stream");
    es.addEventListener("alert_update", (e) => {
      try {
        const updated: FamilyAlert = JSON.parse((e as MessageEvent).data);
        if (updated.id !== activeAlertId) return;
        if (updated.status === "approved_by_family" && updated.payment) {
          setFamilyStatusNote("approved");
          setTurn((prev) => {
            if (!prev) return prev;
            const resolvedLang: UILang =
              prev.reply.lang === "mr" || prev.reply.lang === "hi" ? prev.reply.lang : "en";
            const msg = UI_STRINGS[resolvedLang].familyApproved;
            voice.speak(msg, resolvedLang);
            return {
              ...prev,
              state: "HANDOFF",
              risk: { ...prev.risk, level: "allow", reason_text: msg },
              reply: { text: msg, lang: resolvedLang, ask: "none" },
              payment: updated.payment!,
            };
          });
        } else if (updated.status === "confirmed_scam") {
          setFamilyStatusNote("confirmed_scam");
        }
      } catch {
        // ignore parse error
      }
    });
    return () => {
      es.close();
    };
  }, [turn?.family_alert_id, voice]);

  useEffect(() => {
    return () => {
      if (autoListenTimerRef.current !== null) {
        window.clearTimeout(autoListenTimerRef.current);
      }
    };
  }, []);

  const uiLang: UILang =
    langHint !== "auto"
      ? langHint
      : turn?.reply.lang === "hi" || turn?.reply.lang === "mr" || turn?.reply.lang === "en"
      ? turn.reply.lang
      : "en";
  const t = UI_STRINGS[uiLang];

  const isBasicVoiceMode = !config?.keys.sarvam || voice.basicVoiceFallback;
  const needsConfirmation =
    turn?.reply.ask === "confirm" ||
    turn?.reply.ask === "second_confirm" ||
    turn?.reply.ask === "clarify_confirm" ||
    turn?.reply.ask === "phone_pressure_question" ||
    voice.showBigFallbackButtons;

  const riskClass =
    turn?.risk.level === "block"
      ? "risk-block"
      : turn?.risk.level === "warn"
      ? "risk-warn"
      : "risk-allow";

  return (
    <main className="app-shell">
      {loading && (
        <div className="loading-overlay">
          <div className="loading-spinner"></div>
          <div className="loading-text">{t.thinking}</div>
        </div>
      )}
      <header className="topbar">
        <a href="/" className="brand">
          Bolo Pay
        </a>
        <span className={`badge ${isBasicVoiceMode ? "badge-basic" : ""}`}>
          {isBasicVoiceMode ? "Basic voice mode" : "Sarvam voice mode"}
        </span>
        <a href="/family" className="nav-link">
          {t.familyAlerts}
        </a>
      </header>

      {familyStatusNote === "approved" && (
        <div className="risk-banner" style={{ background: "#e8f5e9", color: "#1b5e20", border: "2px solid #2e7d32", marginBottom: "16px" }}>
          <span>{t.familyApproved}</span>
        </div>
      )}

      {familyStatusNote === "confirmed_scam" && (
        <div className="risk-banner block" style={{ marginBottom: "16px" }}>
          <span>{t.familyConfirmedScam}</span>
        </div>
      )}

      {turn && turn.risk.level && turn.risk.level !== "allow" && (
        <div
          className={`risk-banner ${turn.risk.level}`}
          style={{ marginBottom: "16px" }}
        >
          <span>{turn.risk.level.toUpperCase()} — {turn.risk.reason_text}</span>
        </div>
      )}
      <div className="controls-row">
        <label htmlFor="lang-select" style={{ fontSize: "18px", fontWeight: 700 }}>
          {t.language}
        </label>
        <select
          id="lang-select"
          className="lang-select"
          value={langHint}
          onChange={(e) => setLangHint(e.target.value as LangHint)}
        >
          <option value="auto">Auto (HI / MR / EN)</option>
          <option value="hi">Hindi (हिन्दी)</option>
          <option value="mr">Marathi (मराठी)</option>
          <option value="en">English</option>
        </select>
      </div>

      <section className="mic-area">
        <button
          type="button"
          className={`mic-btn ${voice.listening ? "listening" : ""}`}
          onClick={() => voice.startListening(langHint)}
          aria-label={t.tapToSpeak}
        >
          {voice.listening ? t.listening : t.tapToSpeak}
        </button>
        {voice.speaking && (
          <div className="voice-status" style={{ color: "#1a237e", fontWeight: 700 }}>
            🔊 {t.speaking}
          </div>
        )}
        {voice.voiceStatus && <div className="voice-status">{voice.voiceStatus}</div>}
      </section>

      {transcript && (
        <section className="card">
          <div className="card-label">{t.youSaid}</div>
          <div>{transcript}</div>
        </section>
      )}

      {turn && (
        <section className={`card ${riskClass}`}>
          <div className="card-label" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span>
              Bolo Pay ({turn.risk.level.toUpperCase()} · score {turn.risk.score})
            </span>
            <button
              type="button"
              onClick={() => voice.speak(turn.reply.text, turn.reply.lang)}
              style={{
                padding: "8px 14px",
                fontSize: "16px",
                fontWeight: 700,
                borderRadius: "8px",
                border: "2px solid var(--primary)",
                background: "#fff",
                color: "var(--primary)",
                cursor: "pointer",
              }}
            >
              🔊 {t.repeat}
            </button>
          </div>
          <div style={{ fontWeight: 700 }}>{turn.reply.text}</div>
          {turn.risk.reason_text && (
            <div style={{ fontSize: "18px", marginTop: "8px" }}>{turn.risk.reason_text}</div>
          )}
        </section>
      )}

      {needsConfirmation && (
        <section className="yes-no-row">
          <button
            type="button"
            className="btn-yes"
            disabled={loading}
            onClick={() => sendTurn("Haan", 1.0, langHint, voice.speak, false)}
          >
            {t.yes}
          </button>
          <button
            type="button"
            className="btn-no"
            disabled={loading}
            onClick={() => sendTurn("Nahi", 1.0, langHint, voice.speak, false)}
          >
            {t.no}
          </button>
        </section>
      )}

      {turn?.payment.status === "ready" && turn.payment.upi_link && (
        <section className="card risk-allow">
          <div className="card-label">{t.upiReady}</div>
          <div>{t.upiHint}</div>
          <a href={turn.payment.upi_link} className="btn-upi">
            {t.openUpi}
          </a>
          <div className="disclaimer">{t.upiDisclaimer}</div>
        </section>
      )}

      {turn?.payment.status === "ready" && turn.payment.simulated_receipt && (
        <section className="card risk-allow">
          <div className="card-label">{t.simReceipt}</div>
          <div>
            <strong>Payee:</strong> {turn.payment.simulated_receipt.payee}
          </div>
          <div>
            <strong>Amount:</strong> ₹{turn.payment.simulated_receipt.amount}
          </div>
          <div>
            <strong>Receipt ID:</strong> {turn.payment.simulated_receipt.receipt_id}
          </div>
          <div className="disclaimer">{turn.payment.simulated_receipt.note}</div>
        </section>
      )}

      <section className="card">
        <div className="card-label">Demo Phrases (No Mic Needed)</div>
        <div className="demo-grid">
          {DEMO_PHRASES.map((item) => (
            <button
              key={item.label}
              type="button"
              className="demo-btn"
              disabled={loading}
              onClick={() =>
                sendTurn(item.text, item.confidence ?? 1.0, item.langHint, voice.speak, false)
              }
            >
              {item.label}
            </button>
          ))}
        </div>
      </section>

      <section style={{ marginBottom: "24px" }}>
        <button
          type="button"
          className="debug-toggle"
          onClick={() => setDebugOpen((prev) => !prev)}
        >
          {debugOpen ? "Hide Debug Drawer ▲" : "Show Debug Drawer ▼"}
        </button>
        {debugOpen && (
          <pre className="debug-pre">
            {JSON.stringify(
              {
                heard_text: transcript,
                confidence,
                latency_ms: latencyMs,
                config,
                response: turn,
              },
              null,
              2
            )}
          </pre>
        )}
      </section>
    </main>
  );
}
