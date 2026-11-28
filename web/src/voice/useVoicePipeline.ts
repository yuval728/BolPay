import { useCallback, useEffect, useRef, useState } from "react";
import type { PublicConfig } from "../types";

export type LangHint = "auto" | "hi" | "mr" | "en";

interface VoiceResult {
  text: string;
  confidence: number;
  langHint: LangHint;
}

interface UseVoiceOptions {
  config: PublicConfig | null;
  onTranscript: (res: VoiceResult) => void;
}

interface SpeechRecognitionInstance {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

interface SpeechRecognitionEventLike {
  results: ArrayLike<ArrayLike<{ transcript: string; confidence: number }>>;
}

const SPEECH_LANG_MAP: Record<LangHint, string> = {
  auto: "hi-IN",
  hi: "hi-IN",
  mr: "mr-IN",
  en: "en-IN",
};

const TTS_LOCAL_CACHE = new Map<string, string>();

export function useVoicePipeline({ config, onTranscript }: UseVoiceOptions) {
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState<string>("");
  const [silenceRetries, setSilenceRetries] = useState(0);
  const [showBigFallbackButtons, setShowBigFallbackButtons] = useState(false);
  const [basicVoiceFallback, setBasicVoiceFallback] = useState(false);

  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const silenceTimerRef = useRef<number | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const stopSpeechOutput = useCallback(() => {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }
    setSpeaking(false);
  }, []);

  const speakBrowser = useCallback((text: string, lang: string, onEnd?: () => void) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      onEnd?.();
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    const targetCode = lang === "mr" ? "mr-IN" : lang === "en" ? "en-IN" : "hi-IN";
    utter.lang = targetCode;
    const voices = window.speechSynthesis.getVoices();
    const match = voices.find((v) => v.lang.toLowerCase().startsWith(targetCode.slice(0, 2).toLowerCase()));
    if (match) utter.voice = match;
    utter.rate = 0.95;
    setSpeaking(true);
    utter.onend = () => {
      setSpeaking(false);
      onEnd?.();
    };
    utter.onerror = () => {
      setSpeaking(false);
      onEnd?.();
    };
    window.speechSynthesis.speak(utter);
  }, []);

  const speak = useCallback(
    async (text: string, lang: string, onEnd?: () => void) => {
      if (!text) {
        onEnd?.();
        return;
      }
      stopSpeechOutput();

      const playBase64 = async (b64: string) => {
        const audio = new Audio(`data:audio/wav;base64,${b64}`);
        audioRef.current = audio;
        setSpeaking(true);
        audio.onended = () => {
          setSpeaking(false);
          onEnd?.();
        };
        audio.onerror = () => {
          setSpeaking(false);
          speakBrowser(text, lang, onEnd);
        };
        try {
          await audio.play();
        } catch {
          setSpeaking(false);
          speakBrowser(text, lang, onEnd);
        }
      };

      const useSarvam = Boolean(config?.keys.sarvam) && !basicVoiceFallback;
      if (useSarvam) {
        const cacheKey = `${lang}:${text}`;
        const cached = TTS_LOCAL_CACHE.get(cacheKey);
        if (cached) {
          await playBase64(cached);
          return;
        }
        try {
          const res = await fetch("/api/tts", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text, lang }),
          });
          if (res.ok) {
            const data = await res.json();
            if (data.audio_base64) {
              TTS_LOCAL_CACHE.set(cacheKey, data.audio_base64);
              await playBase64(data.audio_base64);
              return;
            }
          } else {
            setBasicVoiceFallback(true);
          }
        } catch {
          setBasicVoiceFallback(true);
        }
      }
      speakBrowser(text, lang, onEnd);
    },
    [basicVoiceFallback, config?.keys.sarvam, speakBrowser, stopSpeechOutput]
  );

  const clearSilenceTimer = useCallback(() => {
    if (silenceTimerRef.current !== null) {
      window.clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }
  }, []);

  const startListening = useCallback(
    (langHint: LangHint) => {
      stopSpeechOutput();
      clearSilenceTimer();

      const win = window as unknown as {
        SpeechRecognition?: new () => SpeechRecognitionInstance;
        webkitSpeechRecognition?: new () => SpeechRecognitionInstance;
      };
      const RecognitionCtor = win.SpeechRecognition || win.webkitSpeechRecognition;

      if (!RecognitionCtor) {
        setVoiceStatus("Browser speech is not supported here. Use the demo phrases or Yes/No buttons below.");
        setShowBigFallbackButtons(true);
        return;
      }

      if (listening && recognitionRef.current) {
        recognitionRef.current.stop();
        setListening(false);
        return;
      }

      const rec = new RecognitionCtor();
      rec.lang = SPEECH_LANG_MAP[langHint];
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      recognitionRef.current = rec;

      let gotResult = false;
      setListening(true);
      setVoiceStatus("Listening... Speak now");

      silenceTimerRef.current = window.setTimeout(() => {
        if (!gotResult) {
          rec.stop();
          setListening(false);
          const nextRetries = silenceRetries + 1;
          setSilenceRetries(nextRetries);
          const msg = "Mujhe awaaz nahi aayi, dobara boliye.";
          setVoiceStatus(msg);
          speak(msg, langHint === "auto" ? "hi" : langHint);
          if (nextRetries >= 2) {
            setShowBigFallbackButtons(true);
          }
        }
      }, 8000);

      rec.onresult = (event) => {
        gotResult = true;
        clearSilenceTimer();
        setSilenceRetries(0);
        setListening(false);
        setVoiceStatus("");
        const first = event.results[0]?.[0];
        if (first) {
          onTranscript({
            text: first.transcript,
            confidence: typeof first.confidence === "number" && first.confidence > 0 ? first.confidence : 0.85,
            langHint,
          });
        }
      };

      rec.onerror = (event) => {
        clearSilenceTimer();
        setListening(false);
        if (event.error === "not-allowed" || event.error === "service-not-allowed") {
          setVoiceStatus("Microphone permission denied. Please use the demo phrases or Yes/No buttons below.");
          setShowBigFallbackButtons(true);
        } else {
          setVoiceStatus("Could not hear clearly. Try again or tap a demo phrase below.");
        }
      };

      rec.onend = () => {
        clearSilenceTimer();
        setListening(false);
      };

      try {
        rec.start();
      } catch {
        clearSilenceTimer();
        setListening(false);
        setVoiceStatus("Could not start microphone. Use the demo phrases below.");
      }
    },
    [clearSilenceTimer, listening, onTranscript, silenceRetries, speak, stopSpeechOutput]
  );

  useEffect(() => {
    return () => {
      clearSilenceTimer();
      stopSpeechOutput();
    };
  }, [clearSilenceTimer, stopSpeechOutput]);

  return {
    listening,
    speaking,
    voiceStatus,
    showBigFallbackButtons,
    basicVoiceFallback,
    startListening,
    speak,
    stopSpeechOutput,
  };
}
