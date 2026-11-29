import { useCallback, useEffect, useRef } from "react";
import type { TurnResponse } from "../types";
import type { LangHint } from "../voice/useVoicePipeline";

interface UseVoiceTurnOptions {
  onError?: (message: string | null) => void;
  onTurn: (turn: TurnResponse | null) => void;
  onTranscript: (text: string, confidence: number) => void;
  onLatency: (ms: number) => void;
  onLoading: (loading: boolean) => void;
  onFamilyStatus: (status: "approved" | "confirmed_scam" | null) => void;
}

export function useVoiceTurn({
  onTurn,
  onError,
  onTranscript,
  onLatency,
  onLoading,
  onFamilyStatus,
}: UseVoiceTurnOptions) {
  const sessionIdRef = useRef<string>(`sess-${Math.random().toString(36).slice(2, 10)}`);
  const autoListenTimerRef = useRef<number | null>(null);
  const requestVersion = useRef(0);
  const busy = useRef(false);
  const lastInputWasVoiceRef = useRef<boolean>(false);

  const speakRef = useRef<(t: string, l: string, onEnd?: () => void) => void>(() => {});
  const startListeningRef = useRef<(hint: LangHint) => void>(() => {});

  const sendTurn = useCallback(
    async (
      text: string,
      conf: number,
      hint: LangHint,
      speakReply: (t: string, l: string, onEnd?: () => void) => void,
      fromVoice = false,
    ) => {
      if (busy.current) return;
      busy.current = true;
      const version = ++requestVersion.current;
      onError?.(null);
      if (autoListenTimerRef.current !== null) {
        window.clearTimeout(autoListenTimerRef.current);
        autoListenTimerRef.current = null;
      }
      lastInputWasVoiceRef.current = fromVoice;
      onTranscript(text, conf);
      onFamilyStatus(null);
      onLoading(true);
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
        if (!res.ok) throw new Error("Could not process your request. Please try again.");
        const data: TurnResponse = await res.json();
        if (data.payment.upi_link && !/Android/i.test(navigator.userAgent)) {
          const simulated = await fetch("/api/payment/simulate", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ payee: data.entities.payee, amount: data.entities.amount, bill_type: data.entities.bill_type }),
          });
          if (!simulated.ok) throw new Error("Simulation unavailable");
          data.payment = { status: "ready", mode: "simulated", verified: false, upi_link: null, simulated_receipt: (await simulated.json()).receipt };
          data.reply = { text: "Desktop demo: simulated receipt prepared. No money moved.", lang: "en", ask: "none" };
        }
        if (version !== requestVersion.current) return;
        onLatency(Math.round(performance.now() - t0));
        onTurn(data);

        const shouldAutoListen =
          fromVoice &&
          (data.reply.ask === "confirm" ||
            data.reply.ask === "second_confirm" ||
            data.reply.ask === "clarify_confirm" ||
            data.reply.ask === "phone_pressure_question");
        const followupHint: LangHint = hint === "auto"
          ? (data.language === "en" || data.language === "mr" ? data.language : "hi")
          : hint;

        speakReply(data.reply.text, data.reply.lang, () => {
          if (shouldAutoListen && version === requestVersion.current) {
            autoListenTimerRef.current = window.setTimeout(() => {
              startListeningRef.current(followupHint);
            }, 300);
          }
        });
      } catch {
        if (version === requestVersion.current) {
          onTurn(null);
          onError?.("Could not process your request. Please try again or use a demo phrase.");
        }
      } finally {
        busy.current = false;
        onLoading(false);
      }
    },
    [onTranscript, onFamilyStatus, onLoading, onLatency, onTurn, onError],
  );

  useEffect(() => () => {
    ++requestVersion.current;
    if (autoListenTimerRef.current !== null) window.clearTimeout(autoListenTimerRef.current);
  }, []);

  return {
    sessionIdRef,
    autoListenTimerRef,
    lastInputWasVoiceRef,
    speakRef,
    startListeningRef,
    sendTurn,
  };
}
