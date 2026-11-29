import { useCallback, useRef } from "react";
import type { TurnResponse } from "../types";
import type { LangHint } from "../voice/useVoicePipeline";

interface UseVoiceTurnOptions {
  onTurn: (turn: TurnResponse | null) => void;
  onTranscript: (text: string, confidence: number) => void;
  onLatency: (ms: number) => void;
  onLoading: (loading: boolean) => void;
  onFamilyStatus: (status: "approved" | "confirmed_scam" | null) => void;
}

export function useVoiceTurn({
  onTurn,
  onTranscript,
  onLatency,
  onLoading,
  onFamilyStatus,
}: UseVoiceTurnOptions) {
  const sessionIdRef = useRef<string>(`sess-${Math.random().toString(36).slice(2, 10)}`);
  const autoListenTimerRef = useRef<number | null>(null);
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
        const data: TurnResponse = await res.json();
        onLatency(Math.round(performance.now() - t0));
        onTurn(data);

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
        onLoading(false);
      }
    },
    [onTranscript, onFamilyStatus, onLoading, onLatency, onTurn],
  );

  return {
    sessionIdRef,
    autoListenTimerRef,
    lastInputWasVoiceRef,
    speakRef,
    startListeningRef,
    sendTurn,
  };
}
