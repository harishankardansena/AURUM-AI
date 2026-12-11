import React, { useEffect, useState } from "react";
import { api } from "../services/api";

export default function AdminPage() {
  const [authed, setAuthed] = useState(Boolean(localStorage.getItem("aurum_admin_token")));
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [info, setInfo] = useState(null);
  const [starting, setStarting] = useState(false);

  async function refresh() {
    try {
      setInfo(await api.adminStatus());
    } catch {
      localStorage.removeItem("aurum_admin_token");
      setAuthed(false);
    }
  }

  useEffect(() => {
    if (authed) refresh();
  }, [authed]);

  async function handleLogin(e) {
    e.preventDefault();
    setErr("");
    try {
      const res = await api.adminLogin(email, password);
      localStorage.setItem("aurum_admin_token", res.admin_token);
      setAuthed(true);
    } catch (error) {
      setErr(error.message);
    }
  }

  if (!authed) {
    return (
      <div className="auth-wrap">
        <form className="auth-card" onSubmit={handleLogin}>
          <div className="brand">NEXORA ADMIN</div>
          <p style={{ color: "var(--muted)", fontSize: 13 }}>Admin access only</p>
          <input type="email" placeholder="Admin Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <input type="password" placeholder="Admin Password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          {err && <div className="err">{err}</div>}
          <button className="btn-primary" type="submit">Login as Admin</button>
        </form>
      </div>
    );
  }

  return (
    <div className="auth-wrap">
      <div className="card" style={{ width: "100%", maxWidth: 460 }}>
        <div className="row">
          <span className="brand" style={{ fontSize: 20 }}>NEXORA ADMIN</span>
          <button className="btn-ghost" onClick={() => { localStorage.removeItem("aurum_admin_token"); setAuthed(false); }}>Logout</button>
        </div>
        <div className="row">
          <strong>Kaggle AI Engine</strong>
          <span className="status-pill">
            <span className={`dot ${info?.online ? "ok" : "off"}`} />
            {info?.online ? "Online (GPU T4 x2)" : "Offline"}
          </span>
        </div>
        <p style={{ fontSize: 13, color: "var(--muted)" }}>Kaggle: {info?.kaggle_status || "Checking..."}</p>
        <p style={{ fontSize: 12, color: "var(--muted)" }}>Auto-shutdown: Stops after 5 minutes of inactivity.</p>
        <div className="row">
          <button className="btn-ghost" onClick={refresh}>Refresh Status</button>
          <button
            className="btn-primary"
            disabled={starting}
            onClick={async () => {
              setStarting(true);
              try {
                const res = await api.startAi();
                alert(res.message || "Kaggle AI Engine starting!");
                await refresh();
              } catch (e) {
                alert(e.message);
              } finally {
                setStarting(false);
              }
            }}
          >
            {starting ? "Starting..." : "Start Aurum AI (GPU)"}
          </button>
        </div>
      </div>
    </div>
  );
}
