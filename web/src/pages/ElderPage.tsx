import { useCallback, useEffect, useRef, useState } from "react";
import type { PublicConfig, TurnResponse } from "../types";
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

export function ElderPage() {
  const [config, setConfig] = useState<PublicConfig | null>(null);
  const [langHint, setLangHint] = useState<LangHint>("auto");
  const [transcript, setTranscript] = useState<string>("");
  const [confidence, setConfidence] = useState<number>(1.0);
  const [turn, setTurn] = useState<TurnResponse | null>(null);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);
  const [debugOpen, setDebugOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  const sessionIdRef = useRef<string>(`sess-${Math.random().toString(36).slice(2, 10)}`);

  useEffect(() => {
    fetch("/api/config")
      .then((r) => r.json())
      .then((data: PublicConfig) => setConfig(data))
      .catch(() => setConfig(null));
  }, []);

  const sendTurn = useCallback(
    async (text: string, conf: number, hint: LangHint, speakReply: (t: string, l: string) => void) => {
      setTranscript(text);
      setConfidence(conf);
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
        speakReply(data.reply.text, data.reply.lang);
      } finally {
        setLoading(false);
      }
    },
    []
  );

  const speakRef = useRef<(t: string, l: string) => void>(() => {});

  const voice = useVoicePipeline({
    config,
    onTranscript: (res) => {
      sendTurn(res.text, res.confidence, res.langHint, speakRef.current);
    },
  });

  speakRef.current = voice.speak;

  const isBasicVoiceMode = !config?.keys.sarvam || voice.basicVoiceFallback;
  const needsConfirmation =
    turn?.reply.ask === "confirm" ||
    turn?.reply.ask === "second_confirm" ||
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
          <div className="loading-text">Bolo Pay is thinking...</div>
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
          Family Alerts
        </a>
      </header>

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
          Language:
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
          aria-label="Tap to Speak"
        >
          {voice.listening ? "Listening..." : "Tap to\nSpeak"}
        </button>
        {voice.voiceStatus && <div className="voice-status">{voice.voiceStatus}</div>}
      </section>

      {transcript && (
        <section className="card">
          <div className="card-label">You said</div>
          <div>{transcript}</div>
        </section>
      )}

      {turn && (
        <section className={`card ${riskClass}`}>
          <div className="card-label">
            Bolo Pay ({turn.risk.level.toUpperCase()} · score {turn.risk.score})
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
            onClick={() => sendTurn("Haan", 1.0, langHint, voice.speak)}
          >
            YES (हाँ / हो)
          </button>
          <button
            type="button"
            className="btn-no"
            disabled={loading}
            onClick={() => sendTurn("Nahi", 1.0, langHint, voice.speak)}
          >
            NO (नहीं / नाही)
          </button>
        </section>
      )}

      {turn?.payment.status === "ready" && turn.payment.upi_link && (
        <section className="card risk-allow">
          <div className="card-label">UPI Handoff Ready</div>
          <div>Tap below to open your UPI app. Enter your PIN only inside your UPI app.</div>
          <a href={turn.payment.upi_link} className="btn-upi">
            Open UPI App
          </a>
          <div className="disclaimer">
            Opening UPI does not confirm payment completion. Please verify inside your UPI app.
          </div>
        </section>
      )}

      {turn?.payment.status === "ready" && turn.payment.simulated_receipt && (
        <section className="card risk-allow">
          <div className="card-label">Simulated Receipt (Demo)</div>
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
                sendTurn(item.text, item.confidence ?? 1.0, item.langHint, voice.speak)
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
