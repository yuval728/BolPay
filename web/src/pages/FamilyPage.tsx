import { useCallback, useState } from "react";

import { Brand, ShieldIcon } from "../components/Brand";
import { useFamilyAlerts } from "../hooks/useFamilyAlerts";

export function FamilyPage() {
  const [newPayeeName, setNewPayeeName] = useState("");
  const [payeeNotice, setPayeeNotice] = useState("");

  const {
    alerts,
    connected,
    familyPhone,
    trustedPayees,
    busyId,
    handleResolve,
  } = useFamilyAlerts();

  const handleAddPayee = useCallback(async (e: React.FormEvent) => {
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
        setPayeeNotice(`Added "${data.payee.display_name}" as a trusted payee.`);
        setNewPayeeName("");
      }
    }
  }, [newPayeeName]);

  const needsReview = alerts.filter(alert => !alert.status || alert.status === "blocked").length;
  return (
    <main className="app-shell family-shell">
      <header className="topbar"><Brand /><nav aria-label="Main navigation"><span className={`badge ${connected ? "badge-connected" : "badge-basic"}`}><span className="status-dot" />{connected ? "Live updates" : "Reconnecting"}</span><a href="/" className="nav-link">Back to Bolo Pay <span aria-hidden="true">↗</span></a></nav></header>
      <section className="family-hero"><div><p className="eyebrow">YOUR FAMILY CIRCLE</p><h1>Closer, even <em>from afar.</em></h1><p>A little reassurance for you. A little more independence for someone you love.</p></div><div className="family-metric"><strong>{needsReview.toString().padStart(2, "0")}</strong><span>awaiting your review</span></div></section>
      <div className="family-layout"><section className="family-feed" aria-label="Payment activity"><div className="feed-heading"><h2>Payment activity</h2><span className="eyebrow">{alerts.length ? `${alerts.length} ${alerts.length === 1 ? "UPDATE" : "UPDATES"}` : "ALL QUIET FOR NOW"}</span></div>
        {alerts.length === 0 ? <div className="empty-state"><div className="empty-emblem"><ShieldIcon /></div><h3>Nothing needs your attention</h3><p>When a payment needs a second look, you’ll find the details here. Your family member stays in control.</p></div> : alerts.map(alert => {
          const status = alert.status || "blocked";
          return <article key={alert.id} className={`card alert-card ${status === "approved_by_family" ? "risk-allow" : "risk-block"}`}>
            <div className="alert-meta"><span className="alert-state">{status === "approved_by_family" ? "Reviewed · Awaiting elder confirmation" : status === "confirmed_scam" ? "Confirmed scam" : "Payment paused"}</span><time dateTime={alert.timestamp}>{new Date(alert.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</time></div>
            <h3 className="alert-payee">{alert.payee}<span>{alert.amount !== null ? `₹${alert.amount.toLocaleString("en-IN")}` : ""}</span></h3>
            <blockquote className="alert-quote">“{alert.attempted_text}”</blockquote><p className="alert-reason">{alert.reason_text}</p>
            <details className="risk-details"><summary>View risk details</summary><p>Risk score: {alert.risk_score}</p><p>{alert.signals.map(signal => `${signal.id.replace(/_/g, " ")} (+${signal.weight})`).join(", ")}</p></details>
            <div className="alert-actions"><a href={`tel:${familyPhone}`} className="alert-action">Call parent ↗</a>{status === "blocked" && <><button type="button" className="alert-action review" disabled={busyId === alert.id} onClick={() => handleResolve(alert.id, "approve")}>Ask parent to confirm</button><button type="button" className="alert-action danger" disabled={busyId === alert.id} onClick={() => handleResolve(alert.id, "confirm_block")}>Confirm scam</button></>}</div>
          </article>;
        })}
      </section>
      <aside className="contacts-card"><p className="eyebrow">FAMILIAR FACES & EVERYDAY BILLS</p><h2>Saved recipients</h2><ul className="contact-list">{trustedPayees.map(payee => <li key={payee.id}><span className="contact-avatar" aria-hidden="true">{payee.display_name.slice(0, 1)}</span>{payee.display_name}</li>)}</ul><form onSubmit={handleAddPayee} className="contact-form"><label htmlFor="new-payee">Add someone you know</label><input id="new-payee" type="text" value={newPayeeName} onChange={e => setNewPayeeName(e.target.value)} placeholder="e.g. Dr. Kulkarni" aria-label="Trusted payee name" /><button type="submit" className="small-primary">Add</button></form>{payeeNotice && <p className="contact-notice" role="status">{payeeNotice}</p>}<p className="disclaimer">Adding a name does not configure a payment address. Your family member still confirms each payment.</p></aside></div>
      <footer className="site-footer"><Brand /><p>Care, without taking over.</p><span>Made for a more familiar tomorrow.</span></footer>
    </main>
  );
}
