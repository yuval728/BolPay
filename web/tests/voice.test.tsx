import React from "react";
import { act, cleanup, fireEvent, render, renderHook, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useVoicePipeline } from "../src/voice/useVoicePipeline";
import { ElderPage } from "../src/pages/ElderPage";
import { useVoiceTurn } from "../src/hooks/useVoiceTurn";
import { useFamilyStream } from "../src/hooks/useFamilyStream";
import type { PublicConfig, TurnResponse } from "../src/types";

const config = (keyed = false): PublicConfig => ({ stt: keyed ? "sarvam" : "browser", tts: keyed ? "sarvam" : "browser", llm: "rules", upi: "simulated", keys: { sarvam: keyed, llm: false } });
const reply: TurnResponse = { intent: "pay_bill", entities: { payee: "Electricity (MSEDCL)", payee_known: true, amount: 1240, bill_type: "electricity" }, language: "en", risk: { score: 0, level: "allow", signals: [], reason_text: "" }, reply: { text: "Confirm Rs 1240 to Electricity?", lang: "en", ask: "confirm" }, state: "READBACK", payment: { status: "none", mode: "none", verified: false, upi_link: null, simulated_receipt: null }, family_alert_id: null };
class Recognition {
  static instances: Recognition[] = [];
  onresult: ((e: unknown) => void) | null = null;
  onerror: ((e: unknown) => void) | null = null;
  onend: (() => void) | null = null;
  start = vi.fn(); stop = vi.fn();
  constructor() { Recognition.instances.push(this); }
  result(text: string) { this.onresult?.({ results: [[{ transcript: text, confidence: 0.9 }]] }); }
  resultSegments(...texts: string[]) { this.onresult?.({ results: texts.map(transcript => [{ transcript, confidence: 0.9 }]) }); }
  end() { this.onend?.(); }
}
class Player {
  static instances: Player[] = [];
  onended: (() => void) | null = null; onerror: (() => void) | null = null;
  play = vi.fn().mockResolvedValue(undefined); pause = vi.fn();
  constructor(public src: string) { Player.instances.push(this); }
}
class Recorder {
  static instances: Recorder[] = [];
  static isTypeSupported = () => true;
  mimeType = "audio/webm;codecs=opus";
  state = "inactive";
  ondataavailable: ((e: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  onerror: (() => void) | null = null;
  constructor() { Recorder.instances.push(this); }
  start() { this.state = "recording"; }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["encoded microphone audio"], { type: this.mimeType }) });
    this.onstop?.();
  }
}
class Events {
  static instances: Events[] = [];
  listeners: Record<string, (event: unknown) => void> = {};
  close = vi.fn();
  constructor() { Events.instances.push(this); }
  addEventListener(name: string, handler: (event: unknown) => void) { this.listeners[name] = handler; }
  emit(name: string, data: unknown) { this.listeners[name]?.({ data: JSON.stringify(data) }); }
}
let speak: ReturnType<typeof vi.fn>;
let trackStop: ReturnType<typeof vi.fn>;
const ok = (data: unknown) => ({ ok: true, json: async () => data });
beforeEach(() => {
  Recognition.instances = []; Player.instances = []; Recorder.instances = []; Events.instances = [];
  speak = vi.fn(); trackStop = vi.fn();
  vi.stubGlobal("SpeechRecognition", Recognition); vi.stubGlobal("Audio", Player);
  vi.stubGlobal("SpeechSynthesisUtterance", class { constructor(public text: string) {} });
  vi.stubGlobal("speechSynthesis", { cancel: vi.fn(), getVoices: () => [], speak });
  vi.stubGlobal("EventSource", Events); vi.stubGlobal("MediaRecorder", Recorder);
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value: { getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [{ stop: trackStop }] }) } });
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.useRealTimers(); });

describe("voice pipeline", () => {
  it("delivers browser recognition to the latest callback", async () => {
    const callback = vi.fn();
    const { result } = renderHook(() => useVoicePipeline({ config: config(), onTranscript: callback }));
    await act(async () => { await result.current.startListening("en"); });
    act(() => Recognition.instances[0].result("Pay my electricity bill"));
    expect(callback).not.toHaveBeenCalled();
    act(() => Recognition.instances[0].end());
    expect(callback).toHaveBeenCalledWith({ text: "Pay my electricity bill", confidence: 0.9, langHint: "en" });
  });
  it("collects speech segments and delivers one complete utterance", async () => {
    const callback = vi.fn();
    const { result } = renderHook(() => useVoicePipeline({ config: config(), onTranscript: callback }));
    await act(async () => { await result.current.startListening("en"); });
    act(() => Recognition.instances[0].resultSegments("Pay", "my", "electricity bill"));
    expect(callback).not.toHaveBeenCalled();
    act(() => Recognition.instances[0].end());
    expect(callback).toHaveBeenCalledTimes(1);
    expect(callback).toHaveBeenCalledWith({ text: "Pay my electricity bill", confidence: 0.9, langHint: "en" });
  });
  it("records encoded audio and uploads it to Sarvam STT", async () => {
    const callback = vi.fn();
    const fetcher = vi.fn().mockResolvedValue(ok({ text: "बिजली का बिल भर दो", confidence: null })); vi.stubGlobal("fetch", fetcher);
    const { result } = renderHook(() => useVoicePipeline({ config: config(true), onTranscript: callback }));
    await act(async () => { await result.current.startListening("hi"); });
    await act(async () => { await result.current.startListening("hi"); });
    await waitFor(() => expect(callback).toHaveBeenCalled());
    expect(fetcher.mock.calls[0][0]).toBe("/api/stt");
    const body = fetcher.mock.calls[0][1].body as FormData;
    expect(body.get("lang_hint")).toBe("hi"); expect(body.get("file")).toBeInstanceOf(Blob);
    expect(trackStop).toHaveBeenCalled();
  });
  it("falls back to browser recognition after Sarvam failure", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false }));
    const { result } = renderHook(() => useVoicePipeline({ config: config(true), onTranscript: vi.fn() }));
    await act(async () => { await result.current.startListening("mr"); });
    await act(async () => { await result.current.startListening("mr"); });
    await waitFor(() => expect(Recognition.instances).toHaveLength(1));
    expect(result.current.basicVoiceFallback).toBe(true);
  });
  it("shows permission denial without retrying another microphone API", async () => {
    vi.mocked(navigator.mediaDevices.getUserMedia).mockRejectedValue(new DOMException("Denied", "NotAllowedError"));
    const { result } = renderHook(() => useVoicePipeline({ config: config(true), onTranscript: vi.fn() }));
    await act(async () => { await result.current.startListening("hi"); });
    expect(result.current.voiceStatus).toContain("permission denied");
    expect(Recognition.instances).toHaveLength(0);
  });
  it("discards cancelled recordings and closes their media tracks", async () => {
    const fetcher = vi.fn(); vi.stubGlobal("fetch", fetcher);
    const callback = vi.fn();
    const { result, unmount } = renderHook(() => useVoicePipeline({ config: config(true), onTranscript: callback }));
    await act(async () => { await result.current.startListening("hi"); });
    act(() => result.current.stopListening());
    expect(fetcher).not.toHaveBeenCalled(); expect(callback).not.toHaveBeenCalled();
    expect(trackStop).toHaveBeenCalled(); unmount();
  });
  it("plays all TTS chunks and finishes once", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(ok({ audios: ["chunk1", "chunk2"] })));
    const ended = vi.fn();
    const { result } = renderHook(() => useVoicePipeline({ config: config(true), onTranscript: vi.fn() }));
    await act(async () => { await result.current.speak("Chunked speech", "en", ended); });
    act(() => Player.instances[0].onended?.()); expect(Player.instances).toHaveLength(2);
    act(() => Player.instances[1].onended?.()); expect(ended).toHaveBeenCalledTimes(1);
  });
  it("falls back to browser TTS when provider fails", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false }));
    const { result } = renderHook(() => useVoicePipeline({ config: config(true), onTranscript: vi.fn() }));
    await act(async () => { await result.current.speak("Provider failure", "en"); });
    expect(speak).toHaveBeenCalledTimes(1); expect(result.current.basicVoiceFallback).toBe(true);
  });
  it("does not play a late TTS response after interruption", async () => {
    let resolve!: (value: unknown) => void;
    vi.stubGlobal("fetch", vi.fn().mockImplementation(() => new Promise(r => { resolve = r; })));
    const ended = vi.fn();
    const { result } = renderHook(() => useVoicePipeline({ config: config(true), onTranscript: vi.fn() }));
    let pending: Promise<void>;
    act(() => { pending = result.current.speak("Delayed speech", "en", ended); });
    act(() => result.current.stopSpeechOutput());
    await act(async () => { resolve(ok({ audios: ["late"] })); await pending; });
    expect(Player.instances).toHaveLength(0); expect(speak).not.toHaveBeenCalled(); expect(ended).not.toHaveBeenCalled();
  });
  it("ignores ended callbacks from interrupted speech", async () => {
    const ended = vi.fn();
    const { result } = renderHook(() => useVoicePipeline({ config: config(), onTranscript: vi.fn() }));
    await act(async () => { await result.current.speak("Question", "en", ended); });
    const utter = speak.mock.calls[0][0];
    act(() => result.current.stopSpeechOutput()); act(() => utter.onend());
    expect(ended).not.toHaveBeenCalled();
  });
});

it("routes actual microphone transcripts from ElderPage to /api/turn", async () => {
  const fetcher = vi.fn().mockImplementation(async (url: string) => ok(url === "/api/config" ? config() : reply));
  vi.stubGlobal("fetch", fetcher);
  render(<ElderPage />);
  await waitFor(() => expect(fetcher).toHaveBeenCalledWith("/api/config"));
  fireEvent.click(screen.getByRole("button", { name: /Tap to\s+Speak/i }));
  act(() => Recognition.instances[0].result("Pay my electricity bill"));
  act(() => Recognition.instances[0].end());
  await waitFor(() => expect(fetcher.mock.calls.some(call => call[0] === "/api/turn")).toBe(true));
  const request = fetcher.mock.calls.find(call => call[0] === "/api/turn")!;
  expect(JSON.parse(request[1].body).text).toBe("Pay my electricity bill");
  await screen.findByText("Confirm Rs 1240 to Electricity?");
});

it("shows a recoverable API error instead of reading an invalid response", async () => {
  vi.stubGlobal("fetch", vi.fn().mockImplementation(async (url: string) => url === "/api/config" ? ok(config()) : { ok: false }));
  render(<ElderPage />);
  fireEvent.click(screen.getByRole("button", { name: "Legit (English): Pay my electricity bill" }));
  expect(await screen.findByRole("alert")).toBeTruthy(); expect(speak).not.toHaveBeenCalled();
});

it("keeps family subscription stable across renders and handles a missed resolution snapshot", () => {
  const callback = vi.fn();
  const { rerender } = renderHook(({ value }) => useFamilyStream({ turn: { family_alert_id: "ALT-1" }, onAlertUpdate: value }), { initialProps: { value: callback } });
  rerender({ value: callback }); expect(Events.instances).toHaveLength(1);
  act(() => Events.instances[0].emit("snapshot", [{ id: "ALT-1", status: "approved_by_family", confirmation_turn: reply }]));
  expect(callback).toHaveBeenCalledTimes(1);
});

it("requires a fresh elder confirmation after the family reviews a blocked request", async () => {
  const blocked = { ...reply, state: "BLOCK_SPEAK", family_alert_id: "ALT-1", reply: { ...reply.reply, ask: "none" }, payment: { ...reply.payment, status: "blocked" } };
  let requests = 0;
  const fetcher = vi.fn().mockImplementation(async (url: string) => {
    if (url === "/api/config") return ok(config());
    if (url === "/api/turn") { requests++; return ok(requests === 1 ? blocked : reply); }
    return ok({ alerts: [] });
  });
  vi.stubGlobal("fetch", fetcher);
  render(<ElderPage />);
  fireEvent.click(screen.getByRole("button", { name: /Scam \(Hindi\)/ }));
  await waitFor(() => expect(Events.instances).toHaveLength(1));
  act(() => Events.instances[0].emit("alert_update", { id: "ALT-1", status: "approved_by_family", confirmation_turn: reply, payment: null }));
  await screen.findByRole("button", { name: "YES" });
  expect(requests).toBe(1);
  expect(screen.queryByRole("link", { name: /Open UPI/ })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "YES" }));
  await waitFor(() => expect(requests).toBe(2));
});

it("shows a useful fallback when browser speech is unsupported", async () => {
  vi.stubGlobal("SpeechRecognition", undefined);
  const { result } = renderHook(() => useVoicePipeline({ config: config(), onTranscript: vi.fn() }));
  await act(async () => { await result.current.startListening("en"); });
  expect(result.current.showBigFallbackButtons).toBe(true);
  expect(result.current.listening).toBe(false);
});

it("times out silent browser recognition instead of leaving the microphone active", async () => {
  vi.useFakeTimers();
  const callback = vi.fn();
  const { result } = renderHook(() => useVoicePipeline({ config: config(), onTranscript: callback }));
  await act(async () => { await result.current.startListening("en"); });
  act(() => vi.advanceTimersByTime(30000));
  expect(result.current.listening).toBe(false);
  expect(callback).not.toHaveBeenCalled();
  expect(Recognition.instances[0].stop).toHaveBeenCalled();
});

it("does not lose a microphone callback after a React rerender", async () => {
  const old = vi.fn(); const updated = vi.fn();
  const { result, rerender } = renderHook(({ cb }) => useVoicePipeline({ config: config(), onTranscript: cb }), { initialProps: { cb: old } });
  await act(async () => { await result.current.startListening("en"); });
  rerender({ cb: updated });
  act(() => Recognition.instances[0].result("Pay my electricity bill"));
  act(() => Recognition.instances[0].end());
  expect(updated).toHaveBeenCalledTimes(1); expect(old).not.toHaveBeenCalled();
});

it("uses the detected language for spoken confirmation after auto-detection", async () => {
  vi.useFakeTimers();
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(ok({ ...reply, language: "en" })));
  const { result } = renderHook(() => useVoiceTurn({
    onTurn: vi.fn(), onLoading: vi.fn(), onTranscript: vi.fn(), onLatency: vi.fn(), onFamilyStatus: vi.fn(),
  }));
  const startListening = vi.fn();
  result.current.startListeningRef.current = startListening;
  let speakFinished: (() => void) | undefined;
  const speak = vi.fn((_text: string, _lang: string, onEnd?: () => void) => { speakFinished = onEnd; });
  await act(async () => { await result.current.sendTurn("Pay my electricity bill", 0.9, "auto", speak, true); });
  act(() => speakFinished?.());
  act(() => vi.advanceTimersByTime(300));
  expect(startListening).toHaveBeenCalledWith("en");
});

it("uses a simulated receipt on desktop instead of presenting a UPI link", async () => {
  const onTurn = vi.fn();
  vi.stubGlobal("fetch", vi.fn().mockImplementation(async (url: string) => ok(url === "/api/turn" ? {
    ...reply, payment: { ...reply.payment, status: "ready", mode: "upi_handoff", upi_link: "upi://pay?pa=known@bank&am=1240" },
  } : { receipt: { receipt_id: "SIM-DESKTOP", amount: 1240 } })));
  const { result } = renderHook(() => useVoiceTurn({ onTurn, onLoading: vi.fn(), onTranscript: vi.fn(), onLatency: vi.fn(), onFamilyStatus: vi.fn() }));
  await act(async () => { await result.current.sendTurn("yes", 1, "en", vi.fn()); });
  const turn = onTurn.mock.calls[0][0];
  expect(turn.payment.mode).toBe("simulated"); expect(turn.payment.upi_link).toBeNull();
  expect(turn.payment.simulated_receipt.receipt_id).toBe("SIM-DESKTOP");
});
