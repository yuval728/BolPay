import { useCallback, useEffect, useState } from "react";
import type { FamilyAlert, SavedPayee } from "../types";

interface UseFamilyAlertsResult {
  alerts: FamilyAlert[];
  connected: boolean;
  familyPhone: string;
  trustedPayees: SavedPayee[];
  busyId: string | null;
  handleResolve: (alertId: string, decision: "approve" | "confirm_block") => Promise<void>;
}

export function useFamilyAlerts(): UseFamilyAlertsResult {
  const [alerts, setAlerts] = useState<FamilyAlert[]>([]);
  const [connected, setConnected] = useState(false);
  const [familyPhone, setFamilyPhone] = useState<string>("+919820012345");
  const [trustedPayees, setTrustedPayees] = useState<SavedPayee[]>([]);
  const [busyId, setBusyId] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/family/alerts")
      .then((r) => r.json())
      .then((d) => {
        if (Array.isArray(d.alerts)) setAlerts(d.alerts);
      })
      .catch(() => {});

    fetch("/api/mock")
      .then((r) => r.json())
      .then((d) => {
        if (d.family_phone) setFamilyPhone(d.family_phone);
        if (Array.isArray(d.saved_payees)) setTrustedPayees(d.saved_payees);
      })
      .catch(() => {});

    const es = new EventSource("/api/family/stream");
    es.onopen = () => setConnected(true);
    es.addEventListener("snapshot", (e) => {
      try {
        const list = JSON.parse((e as MessageEvent).data);
        if (Array.isArray(list)) setAlerts(list);
      } catch {
        // ignore parse error
      }
    });
    es.addEventListener("alert", (e) => {
      try {
        const item: FamilyAlert = JSON.parse((e as MessageEvent).data);
        setAlerts((prev) => [item, ...prev.filter((a) => a.id !== item.id)]);
      } catch {
        // ignore parse error
      }
    });
    es.addEventListener("alert_update", (e) => {
      try {
        const updated: FamilyAlert = JSON.parse((e as MessageEvent).data);
        setAlerts((prev) => prev.map((a) => (a.id === updated.id ? updated : a)));
      } catch {
        // ignore parse error
      }
    });
    es.onerror = () => setConnected(false);

    const poll = window.setInterval(() => {
      void fetch("/api/family/alerts").then(r => r.json()).then(d => {
        if (Array.isArray(d.alerts)) setAlerts(d.alerts);
      }).catch(() => {});
    }, 3000);

    return () => {
      window.clearInterval(poll);
      es.close();
    };
  }, []);

  const handleResolve = useCallback(
    async (alertId: string, decision: "approve" | "confirm_block") => {
      setBusyId(alertId);
      try {
        const res = await fetch(`/api/family/alerts/${alertId}/resolve`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ decision }),
        });
        if (res.ok) {
          const data = await res.json();
          if (data.alert) {
            setAlerts((prev) => prev.map((a) => (a.id === alertId ? data.alert : a)));
          }
        }
      } finally {
        setBusyId(null);
      }
    },
    [],
  );

  return {
    alerts,
    connected,
    familyPhone,
    trustedPayees,
    handleResolve,
    busyId,
  };
}
