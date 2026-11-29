import { useEffect, useRef } from "react";
import type { FamilyAlert } from "../types";
interface Options {
  turn: { family_alert_id: string | null } | null;
  voice?: unknown;
  onAlertUpdate: (alert: FamilyAlert) => void;
}
export function useFamilyStream({ turn, onAlertUpdate }: Options) {
  const callback = useRef(onAlertUpdate); callback.current = onAlertUpdate;
  useEffect(() => {
    const id = turn?.family_alert_id;
    if (!id) return;
    let stopped = false;
    let handled = false;
    const accept = (item: FamilyAlert) => {
      if (!stopped && !handled && item.id === id && item.status !== "blocked") {
        handled = true; callback.current(item);
      }
    };
    const es = new EventSource("/api/family/stream");
    es.addEventListener("alert_update", event => {
      try { accept(JSON.parse((event as MessageEvent).data)); } catch { /* retry via polling */ }
    });
    es.addEventListener("snapshot", event => {
      try { (JSON.parse((event as MessageEvent).data) as FamilyAlert[]).forEach(accept); } catch { /* retry */ }
    });
    const poll = window.setInterval(() => {
      void fetch("/api/family/alerts").then(r => r.json()).then(d => d.alerts?.forEach(accept)).catch(() => {});
    }, 3000);
    return () => { stopped = true; es.close(); window.clearInterval(poll); };
  }, [turn?.family_alert_id]);
}
