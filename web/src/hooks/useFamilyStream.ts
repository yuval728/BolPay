import { useEffect, useRef } from "react";
import type { FamilyAlert } from "../types";

interface UseFamilyStreamOptions {
  turn: { family_alert_id: string | null; reply: { lang: string } } | null;
  voice: { speak: (text: string, lang: string) => void };
  onAlertUpdate: (alert: FamilyAlert) => void;
}

export function useFamilyStream({
  turn,
  voice,
  onAlertUpdate,
}: UseFamilyStreamOptions) {
  const activeAlertIdRef = useRef<string | null>(null);

  useEffect(() => {
    const activeAlertId = turn?.family_alert_id;
    if (!activeAlertId) {
      activeAlertIdRef.current = null;
      return;
    }
    if (activeAlertIdRef.current === activeAlertId) {
      return;
    }
    activeAlertIdRef.current = activeAlertId;

    const es = new EventSource("/api/family/stream");
    es.addEventListener("alert_update", (e) => {
      try {
        const updated: FamilyAlert = JSON.parse((e as MessageEvent).data);
        if (updated.id !== activeAlertId) return;
        onAlertUpdate(updated);
      } catch {
        // ignore parse error
      }
    });
    return () => {
      es.close();
      activeAlertIdRef.current = null;
    };
  }, [turn?.family_alert_id, voice, onAlertUpdate]);
}
