import { useCallback, useEffect, useState } from "react";
import type { FamilyAlert, PublicConfig, TurnResponse } from "../types";
import { type LangHint, useVoicePipeline } from "../voice/useVoicePipeline";
import { UI_STRINGS, EXPERIENCE_COPY, resolveUILang } from "../i18n";
import { useVoiceTurn } from "../hooks/useVoiceTurn";
import { Brand, MicIcon, ShieldIcon } from "../components/Brand";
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
  const copy = EXPERIENCE_COPY[uiLang];

  const isBasicVoiceMode = !config?.keys.sarvam || voice.basicVoiceFallback;
  const needsConfirmation =
    turn?.reply.ask === "confirm" ||
    turn?.reply.ask === "second_confirm" ||
    turn?.reply.ask === "clarify_confirm" ||
    turn?.reply.ask === "phone_pressure_question" ||
    voice.showBigFallbackButtons;

  const riskClass =
    familyStatusNote === "approved" ? "risk-warn" : turn?.risk.level === "block"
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
    <main className="app-shell" lang={uiLang === "en" ? "en-IN" : uiLang === "hi" ? "hi-IN" : "mr-IN"}>
      <header className="topbar">
        <Brand />
        <nav aria-label="Main navigation"><span className={`badge ${isBasicVoiceMode ? "badge-basic" : "badge-connected"}`}><span className="status-dot" />{isBasicVoiceMode ? "Basic voice mode" : "Sarvam voice mode"}</span><a href="/family" className="nav-link"><ShieldIcon />{t.familyAlerts}<span aria-hidden="true">↗</span></a></nav>
      </header>

      <section className="hero">
        <p className="eyebrow"><span className="tiny-star" aria-hidden="true">✦</span>{copy.eyebrow}</p>
        <h1>{copy.title}<br /><em>{copy.titleAccent}</em></h1>
        <p className="hero-description">{copy.intro}</p>
      </section>

      {error && <div className="notice notice-error" role="alert">{error}</div>}
      {familyStatusNote === "approved" && <div className="notice notice-review" role="status">{t.familyApproved}</div>}
      {familyStatusNote === "confirmed_scam" && <div className="notice notice-error" role="status">{t.familyConfirmedScam}</div>}

      <div className="experience-grid">
        <div className="conversation-column">
          <section className={`voice-stage ${voice.listening ? "is-listening" : ""}`}>
            <div className="stage-heading"><span className="eyebrow">{copy.companion}</span><span className="stage-status"><span className={`status-dot ${voice.listening ? "active" : ""}`} />{voice.listening ? t.listening : copy.allSet}</span></div>
            <div className="mic-area">
              <div className="mic-orbit"><button type="button" className={`mic-btn ${voice.listening ? "listening" : ""}`} disabled={loading} onClick={() => voice.startListening(langHint)} aria-label={t.tapToSpeak}><MicIcon /><span>{voice.listening ? t.listening : t.tapToSpeak}</span></button></div>
              <p className="voice-prompt">{copy.voiceHint}</p>
              <p className={`voice-status ${voice.voiceStatus || voice.speaking || loading ? "has-status" : ""}`} aria-live="polite">{loading ? t.thinking : voice.speaking ? t.speaking : voice.voiceStatus || copy.micHint}</p>
            </div>
            <div className="language-control"><label htmlFor="lang-select">{copy.language}</label><select id="lang-select" className="lang-select" value={langHint} onChange={e => setLangHint(e.target.value as LangHint)}><option value="auto">Auto (HI / MR / EN)</option><option value="hi">Hindi (हिन्दी)</option><option value="mr">Marathi (मराठी)</option><option value="en">English</option></select></div>
          </section>

          <div className="conversation" aria-live="polite" aria-busy={loading}>
            {transcript && <section className="transcript"><span className="card-label">{t.youSaid}</span><p>“{transcript}”</p></section>}
            {turn && <section className={`card reply-card ${riskClass}`}>
              <div className="reply-heading"><span className="card-label">{copy.reply}</span><button type="button" className="repeat-btn" onClick={() => voice.speak(turn.reply.text, turn.reply.lang)}><span aria-hidden="true">↻</span> {t.repeat}</button></div>
              {turn.risk.level !== "allow" && <div className={`risk-banner ${familyStatusNote === "approved" ? "warn" : turn.risk.level}`}>{turn.risk.level === "block" && familyStatusNote !== "approved" ? copy.paused : copy.review}</div>}
              <p className="reply-text">{turn.reply.text}</p>
              {turn.risk.reason_text && <p className="reason-text">{turn.risk.reason_text}</p>}
            </section>}
          </div>

          {needsConfirmation && <section className="confirmation"><div className="yes-no-row"><button type="button" className="btn-yes" disabled={loading} onClick={handleYes}>{t.yes}<span aria-hidden="true">✓</span></button><button type="button" className="btn-no" disabled={loading} onClick={handleNo}>{t.no}<span aria-hidden="true">×</span></button></div><button type="button" className="cancel-btn" disabled={loading} onClick={() => { voice.stopListening(); void sendTurn("cancel", 1, langHint, voice.speak); }}>{copy.cancel}</button></section>}

          {turn?.payment.status === "ready" && turn.payment.upi_link && <section className="card payment-card"><div className="card-label">{t.upiReady}</div><p>{t.upiHint}</p><a href={turn.payment.upi_link} className="btn-upi">{t.openUpi}<span aria-hidden="true">↗</span></a><p className="disclaimer">{t.upiDisclaimer}</p></section>}
          {turn?.payment.status === "ready" && turn.payment.simulated_receipt && <section className="card receipt-card"><div className="receipt-heading"><span className="receipt-check" aria-hidden="true">✓</span><span className="card-label">{t.simReceipt}</span></div><p className="receipt-amount">₹{turn.payment.simulated_receipt.amount.toLocaleString("en-IN")}</p><p>{turn.payment.simulated_receipt.payee}</p><div className="receipt-reference">{turn.payment.simulated_receipt.receipt_id}</div><p className="disclaimer">{turn.payment.simulated_receipt.note}</p></section>}
        </div>

        <aside className="companion-aside">
          <section className="family-invitation"><div className="family-emblem"><ShieldIcon /></div><span className="eyebrow">FAMILY CIRCLE</span><h2>{copy.family}</h2><p>{copy.familyBody}</p><a href="/family" className="family-cta">{copy.familyLink}<span aria-hidden="true">↗</span></a><div className="family-monogram" aria-hidden="true">B.</div></section>
          <div className="reassurance"><ShieldIcon /><p>{copy.confirmHint}<br /><span>{copy.privacy}</span></p></div>
          {config?.upi === "simulated" && <p className="demo-notice">{copy.demoMode}</p>}
        </aside>
      </div>

      <section className="demo-section"><div className="section-heading"><div><p className="eyebrow">A FEW WAYS TO BEGIN</p><h2>{copy.demo}</h2></div><p>{copy.demoHint}</p></div><div className="demo-grid">{DEMO_PHRASES.map((item,index) => <button key={item.label} type="button" className={`demo-btn demo-${index}`} aria-label={item.label} disabled={loading} onClick={() => handleDemoPhrase(item)}><span className="demo-number">0{index+1}</span><span className="demo-phrase">{item.text}</span><span className="demo-arrow" aria-hidden="true">↗</span><span className="demo-language">{item.langHint === "mr" ? "मराठी" : item.langHint === "hi" ? "हिन्दी" : "English"}</span></button>)}</div></section>

      <footer className="site-footer"><Brand /><p>{copy.footer}</p><span>Made for a more familiar tomorrow.</span></footer>
      <section className="debug-section"><button type="button" className="debug-toggle" onClick={() => setDebugOpen(prev => !prev)}>{debugOpen ? "Hide Debug Drawer ▲" : "Show Debug Drawer ▼"}</button>{debugOpen && <pre className="debug-pre">{JSON.stringify({ heard_text: transcript, latency_ms: latencyMs, config, response: turn }, null, 2)}</pre>}</section>
    </main>
  );
}
