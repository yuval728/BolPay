import { useEffect, useState } from "react";
import type { FamilyAlert } from "../types";

export function FamilyPage() {
  const [alerts, setAlerts] = useState<FamilyAlert[]>([]);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    // Initial fetch
    fetch("/api/family/alerts")
      .then((r) => r.json())
      .then((d) => {
        if (Array.isArray(d.alerts)) setAlerts(d.alerts);
      })
      .catch(() => {});

    // Live SSE stream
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
    es.onerror = () => setConnected(false);

    return () => {
      es.close();
    };
  }, []);

  return (
    <main className="app-shell">
      <header className="topbar">
        <a href="/" className="brand">
          Bolo Pay
        </a>
        <span className="badge">{connected ? "Live SSE Connected" : "Polling / Reconnecting"}</span>
        <a href="/" className="nav-link">
          Back to Elder UI
        </a>
      </header>

      <h1 style={{ fontSize: "26px", margin: "8px 0 16px" }}>Family Safety Alerts</h1>

      {alerts.length === 0 ? (
        <section className="card">
          <div className="card-label">No Blocked Attempts Yet</div>
          <div>
            When Bolo Pay blocks a suspicious payment or scam attempt, an alert card will appear
            here immediately.
          </div>
        </section>
      ) : (
        alerts.map((alert) => (
          <section key={alert.id} className="card risk-block">
            <div className="card-label">
              BLOCKED · Risk Score {alert.risk_score} · {new Date(alert.timestamp).toLocaleTimeString()}
            </div>
            <div>
              <strong>Attempted Payee:</strong> {alert.payee}
              {alert.amount !== null ? ` (₹${alert.amount})` : ""}
            </div>
            <div style={{ marginTop: "6px" }}>
              <strong>Heard:</strong> &ldquo;{alert.attempted_text}&rdquo;
            </div>
            <div style={{ marginTop: "6px" }}>
              <strong>Reason:</strong> {alert.reason_text}
            </div>
            <div style={{ marginTop: "8px", fontSize: "16px" }}>
              <strong>Signals:</strong>{" "}
              {alert.signals.map((s) => `${s.id} (+${s.weight})`).join(", ")}
            </div>
          </section>
        ))
      )}
    </main>
  );
}
