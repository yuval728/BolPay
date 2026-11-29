import { useCallback, useEffect, useRef, useState } from "react";
import type { PublicConfig } from "../types";

export type LangHint = "auto" | "hi" | "mr" | "en";
export interface VoiceResult { text: string; confidence: number; langHint: LangHint }
interface Options { config: PublicConfig | null; onTranscript: (result: VoiceResult) => void }
interface Recognition {
  lang: string; interimResults: boolean; continuous: boolean; maxAlternatives: number;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string; confidence: number }> & { isFinal?: boolean }> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null; onend: (() => void) | null;
  start(): void; stop(): void;
}
const LANG = { auto: "hi-IN", hi: "hi-IN", mr: "mr-IN", en: "en-IN" };
const cache = new Map<string, string[]>();

async function toMono16kWav(recording: Blob): Promise<Blob> {
  const AudioContextCtor = window.AudioContext;
  if (!AudioContextCtor) return recording;
  const context = new AudioContextCtor();
  try {
    const decoded = await context.decodeAudioData(await recording.arrayBuffer());
    const sampleRate = 16000;
    const frameCount = Math.max(1, Math.floor(decoded.duration * sampleRate));
    const pcm = new DataView(new ArrayBuffer(44 + frameCount * 2));
    const write = (offset: number, value: string) => {
      for (let i = 0; i < value.length; i++) pcm.setUint8(offset + i, value.charCodeAt(i));
    };
    write(0, "RIFF"); pcm.setUint32(4, 36 + frameCount * 2, true); write(8, "WAVE");
    write(12, "fmt "); pcm.setUint32(16, 16, true); pcm.setUint16(20, 1, true);
    pcm.setUint16(22, 1, true); pcm.setUint32(24, sampleRate, true);
    pcm.setUint32(28, sampleRate * 2, true); pcm.setUint16(32, 2, true);
    pcm.setUint16(34, 16, true); write(36, "data"); pcm.setUint32(40, frameCount * 2, true);
    const channels = Array.from({ length: decoded.numberOfChannels }, (_, channel) => decoded.getChannelData(channel));
    for (let i = 0; i < frameCount; i++) {
      const sourcePosition = i * decoded.sampleRate / sampleRate;
      const left = Math.floor(sourcePosition);
      const fraction = sourcePosition - left;
      let sample = 0;
      for (const channel of channels) {
        const a = channel[Math.min(left, channel.length - 1)] ?? 0;
        const b = channel[Math.min(left + 1, channel.length - 1)] ?? a;
        sample += a + (b - a) * fraction;
      }
      sample = Math.max(-1, Math.min(1, sample / channels.length));
      pcm.setInt16(44 + i * 2, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
    }
    return new Blob([pcm], { type: "audio/wav" });
  } finally {
    await context.close().catch(() => {});
  }
}

export function useVoicePipeline({ config, onTranscript }: Options) {
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState("");
  const [showBigFallbackButtons, setShowBigFallbackButtons] = useState(false);
  const [sttFallback, setSttFallback] = useState(false);
  const [ttsFallback, setTtsFallback] = useState(false);
  const callback = useRef(onTranscript); callback.current = onTranscript;
  const outputVersion = useRef(0);
  const inputVersion = useRef(0);
  const outputRequest = useRef<AbortController | null>(null);
  const inputRequest = useRef<AbortController | null>(null);
  const audio = useRef<HTMLAudioElement | null>(null);
  const recognition = useRef<Recognition | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const audioContext = useRef<AudioContext | null>(null);
  const timer = useRef<number | null>(null);
  const meter = useRef<number | null>(null);
  const active = useRef(false);
  const retries = useRef(0);

  const clearCapture = useCallback(() => {
    if (timer.current !== null) window.clearTimeout(timer.current);
    if (meter.current !== null) window.clearInterval(meter.current);
    timer.current = null; meter.current = null;
    stream.current?.getTracks().forEach(track => track.stop()); stream.current = null;
    if (audioContext.current) void audioContext.current.close().catch(() => {});
    audioContext.current = null;
  }, []);

  const stopListening = useCallback(() => {
    ++inputVersion.current; active.current = false;
    inputRequest.current?.abort();
    if (recognition.current) {
      recognition.current.onresult = null; recognition.current.onerror = null; recognition.current.onend = null;
      recognition.current.stop(); recognition.current = null;
    }
    if (recorder.current) {
      recorder.current.onstop = null;
      if (recorder.current.state !== "inactive") recorder.current.stop();
      recorder.current = null;
    }
    clearCapture(); setListening(false);
  }, [clearCapture]);

  const stopSpeechOutput = useCallback(() => {
    ++outputVersion.current; outputRequest.current?.abort();
    if (audio.current) {
      audio.current.onended = null; audio.current.onerror = null;
      audio.current.pause(); audio.current = null;
    }
    window.speechSynthesis?.cancel(); setSpeaking(false);
  }, []);

  const speak = useCallback(async (text: string, lang: string, onEnd?: () => void) => {
    stopSpeechOutput();
    const version = outputVersion.current;
    let completed = false;
    const current = () => version === outputVersion.current;
    const finish = () => {
      if (!current() || completed) return;
      completed = true; setSpeaking(false); onEnd?.();
    };
    const browser = () => {
      if (!current()) return;
      if (!window.speechSynthesis || !text) { finish(); return; }
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = lang === "mr" ? "mr-IN" : lang === "en" ? "en-IN" : "hi-IN";
      const voice = window.speechSynthesis.getVoices().find(v => v.lang.startsWith(utter.lang.slice(0, 2)));
      if (voice) utter.voice = voice;
      utter.rate = 0.95; utter.onend = finish; utter.onerror = finish;
      setSpeaking(true); window.speechSynthesis.speak(utter);
    };
    if (config?.keys.sarvam && !ttsFallback) {
      try {
        const key = `${lang}:${text}`;
        let audios = cache.get(key);
        if (!audios) {
          const controller = new AbortController(); outputRequest.current = controller;
          const response = await fetch("/api/tts", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text, lang }), signal: controller.signal,
          });
          if (!response.ok) throw new Error("TTS unavailable");
          const data = await response.json();
          audios = data.audios ?? (data.audio_base64 ? [data.audio_base64] : []);
          if (!audios?.length) throw new Error("Empty audio");
          if (cache.size >= 128) cache.clear();
          cache.set(key, audios);
        }
        if (!current()) return;
        let index = 0;
        let failed = false;
        const fallback = () => {
          if (failed || !current()) return;
          failed = true; setTtsFallback(true); browser();
        };
        const playNext = () => {
          if (!current() || failed) return;
          if (index >= audios!.length) { finish(); return; }
          const player = new Audio(`data:audio/wav;base64,${audios![index++]}`);
          audio.current = player; setSpeaking(true);
          player.onended = playNext; player.onerror = fallback;
          void player.play().catch(fallback);
        };
        playNext(); return;
      } catch {
        if (!current()) return;
        setTtsFallback(true);
      }
    }
    browser();
  }, [config?.keys.sarvam, stopSpeechOutput, ttsFallback]);

  const startListening = useCallback(async (langHint: LangHint) => {
    stopSpeechOutput();
    if (active.current) {
      // A second tap finishes either the recording or the browser recognition.
      if (recorder.current?.state === "recording") recorder.current.stop();
      else if (recognition.current) recognition.current.stop();
      else stopListening();
      return;
    }
    stopListening(); active.current = true;
    const version = inputVersion.current;
    const current = () => version === inputVersion.current;
    const deliver = (text: string, confidence: number) => {
      if (!current()) return;
      active.current = false; setListening(false); clearCapture();
      retries.current = 0; setVoiceStatus("");
      callback.current({ text, confidence, langHint });
    };
    const noSpeech = () => {
      if (!current()) return;
      active.current = false; setListening(false); clearCapture();
      retries.current++;
      setVoiceStatus("No speech heard. Tap the microphone to try again.");
      if (retries.current >= 2) setShowBigFallbackButtons(true);
    };
    const browser = () => {
      if (!current()) return;
      const win = window as unknown as { SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition };
      const Ctor = win.SpeechRecognition ?? win.webkitSpeechRecognition;
      if (!Ctor) {
        active.current = false; setListening(false); setShowBigFallbackButtons(true);
        setVoiceStatus("Speech recognition is unavailable. Use demo phrases or Yes/No buttons."); return;
      }
      const rec = new Ctor(); recognition.current = rec;
      rec.lang = LANG[langHint]; rec.interimResults = true; rec.continuous = true; rec.maxAlternatives = 1;
      let transcript = "";
      let confidence = 0.85;
      let finished = false;
      let silenceTimer: number | null = null;
      const finish = (stopRecognizer = false) => {
        if (finished || !current()) return;
        finished = true;
        if (silenceTimer !== null) window.clearTimeout(silenceTimer);
        silenceTimer = null;
        if (timer.current !== null) window.clearTimeout(timer.current);
        timer.current = null;
        if (recognition.current === rec) recognition.current = null;
        rec.onresult = null; rec.onerror = null; rec.onend = null;
        if (stopRecognizer) { try { rec.stop(); } catch { /* already stopped */ } }
        if (transcript.trim()) deliver(transcript.trim(), confidence);
        else noSpeech();
      };
      rec.onresult = event => {
        // The Web Speech API may emit several interim/final results for one
        // utterance. Keep the current result list and submit only after silence.
        const results = Array.from(event.results);
        transcript = results
          .map(result => result[0]?.transcript.trim() ?? "")
          .filter(Boolean)
          .join(" ");
        if (!transcript) return;
        const latestConfidence = results[results.length - 1]?.[0]?.confidence;
        if (latestConfidence && latestConfidence > 0) confidence = latestConfidence;
        setVoiceStatus("Listening... Speak now");
        if (silenceTimer !== null) window.clearTimeout(silenceTimer);
        silenceTimer = window.setTimeout(() => finish(true), 1600);
      };
      rec.onerror = event => {
        if (!current()) return;
        finish();
        if (event.error === "not-allowed") setVoiceStatus("Microphone permission denied. Use demo phrases.");
        else if (!transcript.trim()) setVoiceStatus("Could not hear clearly. Please try again.");
      };
      rec.onend = () => finish();
      timer.current = window.setTimeout(() => finish(true), 30000);
      setListening(true); setVoiceStatus("Listening... Speak now");
      try { rec.start(); } catch { noSpeech(); }
    };
    if (!config?.keys.sarvam || sttFallback) { browser(); return; }
    try {
      if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") throw new Error("Recording unavailable");
      const media = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!current()) { media.getTracks().forEach(track => track.stop()); return; }
      stream.current = media;
      const mime = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus"].find(type => MediaRecorder.isTypeSupported(type));
      const rec = new MediaRecorder(media, mime ? { mimeType: mime } : undefined); recorder.current = rec;
      const chunks: Blob[] = [];
      rec.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      rec.onerror = () => { if (current()) {
        rec.onstop = null;
        if (rec.state !== "inactive") rec.stop();
        recorder.current = null; clearCapture(); setSttFallback(true); browser();
      } };
      rec.onstop = async () => {
        clearCapture(); recorder.current = null;
        if (!current()) return;
        active.current = false; setListening(false); setVoiceStatus("Understanding...");
        const controller = new AbortController(); inputRequest.current = controller;
        const timeout = window.setTimeout(() => controller.abort(), 15000);
        try {
          const type = rec.mimeType || mime || "audio/webm";
          const recording = new Blob(chunks, { type });
          const wav = await toMono16kWav(recording);
          const form = new FormData();
          form.append("file", wav, wav.type === "audio/wav" ? "speech.wav" : (type.includes("mp4") ? "speech.m4a" : "speech.webm"));
          form.append("lang_hint", langHint);
          const response = await fetch("/api/stt", { method: "POST", body: form, signal: controller.signal });
          if (!response.ok) throw new Error("STT unavailable");
          const data = await response.json();
          if (!data.text?.trim()) { noSpeech(); return; }
          deliver(data.text, typeof data.confidence === "number" ? data.confidence : 0.85);
        } catch {
          if (!current()) return;
          setSttFallback(true); active.current = true;
          setVoiceStatus("Basic voice mode. Please repeat your request."); browser();
        } finally { window.clearTimeout(timeout); }
      };
      rec.start(); setListening(true); setVoiceStatus("Listening... Tap again when finished");
      // Stop after speech followed by silence. Always bound recording duration.
      timer.current = window.setTimeout(() => { if (rec.state === "recording") rec.stop(); }, 20000);
      if (typeof AudioContext !== "undefined") {
        const ctx = new AudioContext(); audioContext.current = ctx;
        const analyser = ctx.createAnalyser(); ctx.createMediaStreamSource(media).connect(analyser);
        const samples = new Uint8Array(analyser.fftSize);
        let heard = false; let lastSpeech = Date.now(); const started = Date.now();
        meter.current = window.setInterval(() => {
          analyser.getByteTimeDomainData(samples);
          const rms = Math.sqrt(samples.reduce((sum, value) => sum + ((value - 128) / 128) ** 2, 0) / samples.length);
          if (rms > 0.02) { heard = true; lastSpeech = Date.now(); }
          if ((heard && Date.now() - lastSpeech > 1200) || (!heard && Date.now() - started > 8000)) {
            if (!heard) { rec.onstop = null; rec.stop(); noSpeech(); }
            else if (rec.state === "recording") rec.stop();
          }
        }, 100);
      }
    } catch (error) {
      if (!current()) return;
      clearCapture();
      if (error instanceof DOMException && error.name === "NotAllowedError") {
        active.current = false; setListening(false); setShowBigFallbackButtons(true);
        setVoiceStatus("Microphone permission denied. Use demo phrases."); return;
      }
      setSttFallback(true); browser();
    }
  }, [clearCapture, config?.keys.sarvam, stopListening, stopSpeechOutput, sttFallback]);

  useEffect(() => () => { stopListening(); stopSpeechOutput(); }, [stopListening, stopSpeechOutput]);
  return { listening, speaking, voiceStatus, showBigFallbackButtons,
    basicVoiceFallback: sttFallback || ttsFallback, startListening, stopListening, speak, stopSpeechOutput };
}
