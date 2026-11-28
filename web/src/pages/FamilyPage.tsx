import { useEffect, useState } from "react";
import type { FamilyAlert, SavedPayee } from "../types";

export function FamilyPage() {
  const [alerts, setAlerts] = useState<FamilyAlert[]>([]);
  const [connected, setConnected] = useState(false);
  const [familyPhone, setFamilyPhone] = useState<string>("+919820012345");
  const [trustedPayees, setTrustedPayees] = useState<SavedPayee[]>([]);
  const [newPayeeName, setNewPayeeName] = useState("");
  const [payeeNotice, setPayeeNotice] = useState("");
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

    return () => {
      es.close();
    };
  }, []);

  const handleResolve = async (alertId: string, decision: "approve" | "confirm_block") => {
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
  };

  const handleAddPayee = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = newPayeeName.trim();
    if (!trimmed) return;
    const res = await fetch("/api/family/payees", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: trimmed }),
    });
    if (res.ok) {
      const data = await res.json();
      if (data.payee) {
        setTrustedPayees((prev) =>
          prev.some((p) => p.id === data.payee.id) ? prev : [...prev, data.payee]
        );
        setPayeeNotice(`Added "${data.payee.display_name}" as a trusted payee.`);
        setNewPayeeName("");
      }
    }
  };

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

      <h1 style={{ fontSize: "26px", margin: "8px 0 16px" }}>Family Safety Co-Pilot</h1>

      <section className="card">
        <div className="card-label">Trusted Contacts &amp; Billers</div>
        <div style={{ fontSize: "16px", marginBottom: "10px", color: "var(--muted)" }}>
          {trustedPayees.map((p) => p.display_name).join(" · ")}
        </div>
        <form onSubmit={handleAddPayee} style={{ display: "flex", gap: "8px" }}>
          <input
            type="text"
            value={newPayeeName}
            onChange={(e) => setNewPayeeName(e.target.value)}
            placeholder="e.g. Dr. Kulkarni"
            aria-label="Trusted payee name"
            style={{
              flex: 1,
              padding: "10px 12px",
              fontSize: "16px",
              borderRadius: "8px",
              border: "1px solid var(--border)",
            }}
          />
          <button
            type="submit"
            style={{
              padding: "10px 14px",
              fontSize: "16px",
              fontWeight: 700,
              borderRadius: "8px",
              border: "none",
              background: "var(--primary)",
              color: "#fff",
              cursor: "pointer",
            }}
          >
            Add
          </button>
        </form>
        {payeeNotice && (
          <div style={{ fontSize: "15px", color: "#2e7d32", marginTop: "8px" }}>{payeeNotice}</div>
        )}
      </section>

      {alerts.length === 0 ? (
        <section className="card">
          <div className="card-label">No Blocked Attempts Yet</div>
          <div>
            When Bolo Pay blocks a suspicious payment or scam attempt, an alert card will appear
            here immediately.
          </div>
        </section>
      ) : (
        alerts.map((alert) => {
          const status = alert.status || "blocked";
          const cardClass =
            status === "approved_by_family" ? "card risk-allow" : "card risk-block";
          const statusLabel =
            status === "approved_by_family"
              ? "APPROVED BY FAMILY"
              : status === "confirmed_scam"
              ? "CONFIRMED SCAM"
              : "BLOCKED";

          return (
            <section key={alert.id} className={cardClass}>
              <div className="card-label">
                {statusLabel} · Risk Score {alert.risk_score} ·{" "}
                {new Date(alert.timestamp).toLocaleTimeString()}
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

              <div style={{ display: "flex", flexWrap: "wrap", gap: "8px", marginTop: "14px" }}>
                <a
                  href={`tel:${familyPhone}`}
                  style={{
                    padding: "10px 14px",
                    fontSize: "16px",
                    fontWeight: 700,
                    borderRadius: "8px",
                    background: "#1a237e",
                    color: "#fff",
                    textDecoration: "none",
                  }}
                >
                  📞 Call Parent
                </a>
                {status === "blocked" && (
                  <>
                    <button
                      type="button"
                      disabled={busyId === alert.id}
                      onClick={() => handleResolve(alert.id, "approve")}
                      style={{
                        padding: "10px 14px",
                        fontSize: "16px",
                        fontWeight: 700,
                        borderRadius: "8px",
                        border: "none",
                        background: "#15803d",
                        color: "#fff",
                        cursor: "pointer",
                      }}
                    >
                      Approve as Safe
                    </button>
                    <button
                      type="button"
                      disabled={busyId === alert.id}
                      onClick={() => handleResolve(alert.id, "confirm_block")}
                      style={{
                        padding: "10px 14px",
                        fontSize: "16px",
                        fontWeight: 700,
                        borderRadius: "8px",
                        border: "none",
                        background: "#b91c1c",
                        color: "#fff",
                        cursor: "pointer",
                      }}
                    >
                      Confirm Scam
                    </button>
                  </>
                )}
              </div>
            </section>
          );
        })
      )}
    </main>
  );
}
