import { useCallback, useEffect, useState } from "react";
import type { FamilyAlert, PublicConfig, TurnResponse } from "../types";
import { type LangHint, useVoicePipeline } from "../voice/useVoicePipeline";
import { UI_STRINGS, resolveUILang } from "../i18n";
import { useVoiceTurn } from "../hooks/useVoiceTurn";
import { useFamilyStream } from "../hooks/useFamilyStream";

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

export function ElderPage() {
  const [config, setConfig] = useState<PublicConfig | null>(null);
  const [langHint, setLangHint] = useState<LangHint>("auto");
  const [transcript, setTranscript] = useState<string>("");
  const [turn, setTurn] = useState<TurnResponse | null>(null);
  const [familyStatusNote, setFamilyStatusNote] = useState<"approved" | "confirmed_scam" | null>(null);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);
  const [debugOpen, setDebugOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const {
    speakRef,
    startListeningRef,
    sendTurn,
  } = useVoiceTurn({
    onTurn: setTurn,
    onError: setError,
    onTranscript: (text) => setTranscript(text),
    onLatency: setLatencyMs,
    onLoading: setLoading,
    onFamilyStatus: setFamilyStatusNote,
  });

  const voice = useVoicePipeline({
    config,
    onTranscript: result => {
      void sendTurn(result.text, result.confidence, result.langHint, speakRef.current, true);
    },
  });

  speakRef.current = voice.speak;
  startListeningRef.current = voice.startListening;

  // Listen for two-way family resolution on blocked alerts
  useFamilyStream({
    turn,
    voice,
    onAlertUpdate: (updated: FamilyAlert) => {
      if (updated.status === "approved_by_family" && updated.confirmation_turn) {
        setFamilyStatusNote("approved");
        setTurn(updated.confirmation_turn);
        voice.speak(updated.confirmation_turn.reply.text, updated.confirmation_turn.reply.lang);
      } else if (updated.status === "confirmed_scam") {
        setFamilyStatusNote("confirmed_scam");
      }
    },
  });

  useEffect(() => {
    fetch("/api/config")
      .then((r) => r.json())
      .then((data: PublicConfig) => setConfig(data))
      .catch(() => setConfig(null));
  }, []);



  const uiLang = resolveUILang(
    langHint,
    turn?.reply.lang ?? null,
  );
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

  const handleYes = useCallback(() => {
    voice.stopListening();
    sendTurn("Haan", 1.0, langHint, voice.speak, false);
  }, [langHint, sendTurn, voice.speak, voice.stopListening]);

  const handleNo = useCallback(() => {
    voice.stopListening();
    sendTurn("Nahi", 1.0, langHint, voice.speak, false);
  }, [langHint, sendTurn, voice.speak, voice.stopListening]);

  const handleDemoPhrase = useCallback(
    (item: (typeof DEMO_PHRASES)[number]) => {
      voice.stopListening();
      sendTurn(item.text, item.confidence ?? 1.0, item.langHint, voice.speak, false);
    },
    [sendTurn, voice.speak, voice.stopListening],
  );

  return (
    <main className="app-shell">
      {loading && (
        <div className="loading-overlay">
          <div className="loading-spinner"></div>
          <div className="loading-text">{t.thinking}</div>
        </div>
      )}
      {error && <div role="alert">{error}</div>}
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
          disabled={loading}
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
            onClick={handleYes}
          >
            {t.yes}
          </button>
          <button
            type="button"
            className="btn-no"
            disabled={loading}
            onClick={handleNo}
          >
            {t.no}
          </button>
        </section>
      )}

      {needsConfirmation && <button type="button" className="btn-no" disabled={loading} onClick={() => {
        voice.stopListening();
        void sendTurn("cancel", 1, langHint, voice.speak);
      }}>Cancel payment</button>}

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
              onClick={() => handleDemoPhrase(item)}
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
