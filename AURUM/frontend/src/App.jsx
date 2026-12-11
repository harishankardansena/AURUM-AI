import React, { useEffect, useRef, useState } from "react";
import { BookOpen, LogOut, Menu, MessageSquare, Paperclip, Plus, Send, Settings, Trash2 } from "lucide-react";
import { api } from "./services/api";
import AdminPage from "./pages/AdminPage";

function BlurImage({ src, alt }) {
  const [loaded, setLoaded] = useState(false);
  const resolvedSrc =
    src.startsWith("/generated_images") && window.location.port !== "8000"
      ? `http://localhost:8000${src}`
      : src;
  return (
    <div
      style={{
        margin: "8px 0",
        borderRadius: "10px",
        overflow: "hidden",
        width: "320px",
        maxWidth: "100%",
        minHeight: loaded ? "auto" : "240px",
        background: "rgba(255,255,255,0.04)",
      }}
    >
      <img
        src={resolvedSrc}
        alt={alt}
        onLoad={() => setLoaded(true)}
        style={{
          width: "100%",
          display: "block",
          borderRadius: "10px",
          filter: loaded ? "blur(0px)" : "blur(16px)",
          transform: loaded ? "scale(1)" : "scale(1.04)",
          transition: "filter 0.55s ease, transform 0.55s ease",
        }}
      />
    </div>
  );
}

function renderMessageContent(text) {
  if (!text) return null;
  const tokenRegex = /(!\[[^\]]*\]\([^)]+\)|\[[^\]]+\]\(https?:\/\/[^\s)]+\)|https?:\/\/[^\s)]+|\*\*[^*]+\*\*)/g;
  const parts = text.split(tokenRegex);
  return parts.map((part, idx) => {
    const mdImg = part.match(/^!\[([^\]]*)\]\(([^)]+)\)$/);
    if (mdImg) {
      return <BlurImage key={idx} src={mdImg[2]} alt={mdImg[1] || "Generated Image"} />;
    }
    const mdLink = part.match(/^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/);
    if (mdLink) {
      return (
        <a key={idx} href={mdLink[2]} target="_blank" rel="noopener noreferrer" style={{ color: "var(--gold)", textDecoration: "underline" }}>
          {mdLink[1]}
        </a>
      );
    }
    if (/^https?:\/\/[^\s)]+$/.test(part)) {
      return (
        <a key={idx} href={part} target="_blank" rel="noopener noreferrer" style={{ color: "var(--gold)", textDecoration: "underline" }}>
          {part}
        </a>
      );
    }
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    return part;
  });
}

export default function App() {
  if (window.location.pathname === "/admin") {
    return <AdminPage />;
  }

  const [user, setUser] = useState(null);
  const [authMode, setAuthMode] = useState("login");
  const [authForm, setAuthForm] = useState({ name: "", email: "", password: "" });
  const [authErr, setAuthErr] = useState("");

  const [tab, setTab] = useState("chat");
  const [aiOnline, setAiOnline] = useState(false);

  const [conversations, setConversations] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [location, setLocation] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [theme, setTheme] = useState(() => localStorage.getItem("aurum_theme") || "dark");
  const [webSearch, setWebSearch] = useState(false);
  const inputRef = useRef(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("aurum_theme", theme);
  }, [theme]);

  const [docs, setDocs] = useState([]);
  const [memories, setMemories] = useState([]);
  const [newMemory, setNewMemory] = useState("");
  const [settings, setSettings] = useState({ system_prompt: "", temperature: 0.7, max_new_tokens: 512 });
  const [adminInfo, setAdminInfo] = useState(null);
  const [startingAi, setStartingAi] = useState(false);

  useEffect(() => {
    if (localStorage.getItem("aurum_token")) {
      api.me().then((u) => {
        setUser(u);
        setSettings(u.settings || {});
      }).catch(() => localStorage.removeItem("aurum_token"));
    }
  }, []);

  useEffect(() => {
    if (!user) return;
    loadConversations();
    api.aiStatus().then((s) => setAiOnline(s.online)).catch(() => setAiOnline(false));

    const cachedLoc = localStorage.getItem("aurum_location");
    const cachedTs = Number(localStorage.getItem("aurum_location_ts") || 0);
    const TWELVE_HOURS = 12 * 60 * 60 * 1000;
    if (cachedLoc && Date.now() - cachedTs < TWELVE_HOURS) {
      setLocation(cachedLoc);
      return;
    }

    const saveLoc = (loc) => {
      setLocation(loc);
      localStorage.setItem("aurum_location", loc);
      localStorage.setItem("aurum_location_ts", String(Date.now()));
    };

    const fallbackIp = () =>
      fetch("https://ipapi.co/json/")
        .then((r) => r.json())
        .then((d) => {
          if (d.city && d.country_name) saveLoc(`${d.city}, ${d.region}, ${d.country_name}`);
        })
        .catch(() => { });

    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${pos.coords.latitude}&lon=${pos.coords.longitude}`)
            .then((r) => r.json())
            .then((d) => {
              const a = d.address || {};
              const city = a.city || a.town || a.village || a.state_district || "";
              const state = a.state || "";
              const country = a.country || "";
              if (city || state) saveLoc([city, state, country].filter(Boolean).join(", "));
              else fallbackIp();
            })
            .catch(fallbackIp);
        },
        fallbackIp,
        { timeout: 5000 }
      );
    } else {
      fallbackIp();
    }
  }, [user]);

  async function loadConversations() {
    const res = await api.listConversations();
    setConversations(res.conversations || []);
  }

  async function selectConversation(id) {
    setActiveConvId(id);
    setTab("chat");
    try {
      const res = await api.getConversation(id);
      setMessages(res.messages || []);
    } catch (err) {
      setMessages([{ role: "assistant", content: `Error loading chat: ${err.message}` }]);
    }
  }

  async function handleAuth(e) {
    e.preventDefault();
    setAuthErr("");
    try {
      const res = authMode === "login"
        ? await api.login({ email: authForm.email, password: authForm.password })
        : await api.register(authForm);
      localStorage.setItem("aurum_token", res.access_token);
      setUser(res.user);
    } catch (err) {
      setAuthErr(err.message);
    }
  }

  async function handleSend(e) {
    e.preventDefault();
    if (!input.trim() || sending) return;
    const text = input.trim();
    setInput("");
    setMessages((m) => [...m, { role: "user", content: text }]);
    setSending(true);
    try {
      const res = await api.sendMessage(text, activeConvId, location, webSearch);
      if (!activeConvId) {
        setActiveConvId(res.conversation_id);
        loadConversations();
      }
      const fullReply = res.reply || "";
      const words = fullReply.split(/(\s+)/);
      setMessages((m) => [...m, { role: "assistant", content: "" }]);
      setSending(false);

      let current = "";
      for (let i = 0; i < words.length; i++) {
        current += words[i];
        const snapshot = current;
        setMessages((m) => [...m.slice(0, -1), { role: "assistant", content: snapshot }]);
        await new Promise((r) => setTimeout(r, 8));
      }
    } catch (err) {
      setMessages((m) => [...m, { role: "assistant", content: `Error: ${err.message}` }]);
      setSending(false);
    }
  }

  async function openKnowledge() {
    setTab("knowledge");
    const [d, m] = await Promise.all([api.listDocuments(), api.listMemories()]);
    setDocs(d.documents || []);
    setMemories(m.memories || []);
  }

  async function handleUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    await api.uploadDocument(file);
    const d = await api.listDocuments();
    setDocs(d.documents || []);
  }

  if (!user) {
    return (
      <div className="auth-wrap">
        <form className="auth-card" onSubmit={handleAuth}>
          <div className="brand">NEXORA AI</div>
          <p style={{ color: "var(--muted)", fontSize: 13 }}>
            {authMode === "login" ? "Sign in to your workspace" : "Create your Nexora account"}
          </p>
          {authMode === "register" && (
            <input placeholder="Name" value={authForm.name} onChange={(e) => setAuthForm({ ...authForm, name: e.target.value })} required />
          )}
          <input type="email" placeholder="Email" value={authForm.email} onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })} required />
          <input type="password" placeholder="Password" value={authForm.password} onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })} required />
          {authErr && <div className="err">{authErr}</div>}
          <button className="btn-primary" type="submit">{authMode === "login" ? "Login" : "Register"}</button>
          <button type="button" style={{ color: "var(--muted)", fontSize: 13 }} onClick={() => setAuthMode(authMode === "login" ? "register" : "login")}>
            {authMode === "login" ? "Need an account? Register" : "Already have an account? Login"}
          </button>
        </form>
      </div>
    );
  }

  return (
    <div className="layout">
      <div className="mobile-bar">
        <button className="btn-ghost" onClick={() => setSidebarOpen(true)}><Menu size={18} /></button>
        <span className="brand" style={{ fontSize: 16 }}>NEXORA</span>
        <div className="status-pill">
          <span className={`dot ${aiOnline ? "ok" : "off"}`} />
          {aiOnline ? "Online" : "Offline"}
        </div>
      </div>
      {sidebarOpen && <div className="sidebar-backdrop" onClick={() => setSidebarOpen(false)} />}
      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="sidebar-header">
          <span className="brand" style={{ fontSize: 18 }}>NEXORA</span>
          <div className="status-pill">
            <span className={`dot ${aiOnline ? "ok" : "off"}`} />
            {aiOnline ? "AI Online" : "AI Offline"}
          </div>
        </div>

        <button className="btn-primary" style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 6 }} onClick={() => { setActiveConvId(null); setMessages([]); setTab("chat"); }}>
          <Plus size={16} /> New Chat
        </button>

        <div className="nav-tabs">
          <button className={`nav-tab ${tab === "chat" ? "active" : ""}`} onClick={() => setTab("chat")}><MessageSquare size={14} /> Chat</button>
          <button className={`nav-tab ${tab === "knowledge" ? "active" : ""}`} onClick={openKnowledge}><BookOpen size={14} /> RAG</button>
          <button className={`nav-tab ${tab === "settings" ? "active" : ""}`} onClick={() => setTab("settings")}><Settings size={14} /> Config</button>
        </div>

        <div className="conv-list">
          {conversations.map((c) => (
            <div key={c.id} className={`conv-item ${activeConvId === c.id ? "active" : ""}`}>
              <button className="conv-title" style={{ flex: 1, textAlign: "left" }} onClick={() => selectConversation(c.id)}>{c.title}</button>
              <button onClick={async () => { await api.deleteConversation(c.id); if (activeConvId === c.id) { setActiveConvId(null); setMessages([]); } loadConversations(); }}>
                <Trash2 size={14} />
              </button>
            </div>
          ))}
        </div>

        <div className="row" style={{ borderTop: "1px solid var(--border)", paddingTop: 10, fontSize: 13 }}>
          <span style={{ color: "var(--muted)" }}>{user.name}</span>
          <button className="btn-ghost" onClick={() => { localStorage.removeItem("aurum_token"); setUser(null); }}><LogOut size={14} /></button>
        </div>
      </aside>

      {tab === "chat" && (
        <main className="main">
          <div className="messages">
            {messages.length === 0 && (
              <div style={{ margin: "auto", color: "var(--muted)", textAlign: "center" }}>
                <div className="brand" style={{ fontSize: 28, marginBottom: 8 }}>NEXORA AI</div>
                <p>Ask anything</p>
              </div>
            )}
            {messages.map((m, i) => (
              <div key={i} className={`msg ${m.role}`}>{renderMessageContent(m.content)}</div>
            ))}
            {sending && (
              <div className="msg assistant">
                <div className="typing-dots"><span /><span /><span /></div>
              </div>
            )}
          </div>
          <form className="composer" onSubmit={handleSend}>
            <label className="btn-ghost" title="Upload PDF, DOC, MD, or Image" style={{ cursor: "pointer", display: "flex", alignItems: "center", padding: "0 10px" }}>
              <Paperclip size={16} />
              <input
                type="file"
                hidden
                accept=".pdf,.doc,.docx,.md,.markdown,.txt,.json,.csv,.png,.jpg,.jpeg,.webp,.bmp"
                onChange={async (e) => {
                  const f = e.target.files?.[0];
                  if (!f) return;
                  try {
                    await api.uploadDocument(f);
                    setMessages((m) => [...m, { role: "assistant", content: `Uploaded **${f.name}** to knowledge base (RAG).` }]);
                  } catch (err) {
                    setMessages((m) => [...m, { role: "assistant", content: `Upload failed: ${err.message}` }]);
                  }
                  e.target.value = "";
                }}
              />
            </label>
            <input ref={inputRef} autoFocus placeholder="Message Nexora..." value={input} onChange={(e) => setInput(e.target.value)} />
            <button className="btn-primary" type="submit" disabled={sending}><Send size={16} /></button>
          </form>
        </main>
      )}

      {tab === "knowledge" && (
        <div className="panel-page">
          <h2>Knowledge & Memory</h2>
          <div className="card">
            <div className="row">
              <strong>Documents (RAG)</strong>
              <label className="btn-primary" style={{ cursor: "pointer" }}>
                Upload File
                <input type="file" accept=".txt,.md,.csv,.json" hidden onChange={handleUpload} />
              </label>
            </div>
            {docs.map((d) => (
              <div key={d.id} className="row">
                <span>{d.filename}</span>
                <button className="btn-ghost" onClick={async () => { await api.deleteDocument(d.id); openKnowledge(); }}><Trash2 size={14} /></button>
              </div>
            ))}
          </div>
          <div className="card">
            <strong>Memories</strong>
            <div className="row">
              <input style={{ flex: 1 }} placeholder="Add a memory..." value={newMemory} onChange={(e) => setNewMemory(e.target.value)} />
              <button className="btn-primary" onClick={async () => { if (!newMemory.trim()) return; await api.addMemory(newMemory); setNewMemory(""); openKnowledge(); }}>Add</button>
            </div>
            {memories.map((m) => (
              <div key={m.id} className="row">
                <span style={{ fontSize: 13 }}>{m.content}</span>
                <button className="btn-ghost" onClick={async () => { await api.deleteMemory(m.id); openKnowledge(); }}><Trash2 size={14} /></button>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "settings" && (
        <div className="panel-page">
          <h2>User Settings</h2>
          <div className="card">
            <div className="row">
              <label>Theme</label>
              <button className="btn-ghost" type="button" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
                {theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"}
              </button>
            </div>
            <label>System Prompt</label>
            <textarea rows={3} value={settings.system_prompt || ""} onChange={(e) => setSettings({ ...settings, system_prompt: e.target.value })} />
            <label>Temperature ({settings.temperature})</label>
            <input type="number" step="0.1" min="0" max="2" value={settings.temperature ?? 0.7} onChange={(e) => setSettings({ ...settings, temperature: parseFloat(e.target.value) })} />
            <label>Max New Tokens</label>
            <input type="number" min="32" max="4096" value={settings.max_new_tokens ?? 512} onChange={(e) => setSettings({ ...settings, max_new_tokens: parseInt(e.target.value, 10) })} />
            <button className="btn-primary" onClick={async () => { await api.updateSettings(settings); alert("Settings saved!"); }}>Save Settings</button>
          </div>
        </div>
      )}
    </div>
  );
}
