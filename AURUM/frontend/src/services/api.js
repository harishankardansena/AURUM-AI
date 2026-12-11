const API_BASE = import.meta.env.VITE_API_URL || (import.meta.env.DEV ? "http://localhost:8000" : "");

function getToken() {
  return localStorage.getItem("aurum_token");
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

export const api = {
  register: (body) => request("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body) => request("/auth/login", { method: "POST", body: JSON.stringify(body) }),
  me: () => request("/auth/me"),

  sendMessage: (message, conversation_id, location, web_search = false) =>
    request("/chat/send", { method: "POST", body: JSON.stringify({ message, conversation_id, location, web_search }) }),
  listConversations: () => request("/chat/conversations"),
  getConversation: (id) => request(`/chat/conversations/${id}`),
  deleteConversation: (id) => request(`/chat/conversations/${id}`, { method: "DELETE" }),

  getSettings: () => request("/settings/"),
  updateSettings: (body) => request("/settings/", { method: "PUT", body: JSON.stringify(body) }),
  aiStatus: () => request("/settings/ai-status"),

  uploadDocument: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/knowledge/upload", { method: "POST", body: form });
  },
  listDocuments: () => request("/knowledge/documents"),
  deleteDocument: (id) => request(`/knowledge/documents/${id}`, { method: "DELETE" }),
  listMemories: () => request("/knowledge/memories"),
  addMemory: (content) => request("/knowledge/memories", { method: "POST", body: JSON.stringify({ content }) }),
  deleteMemory: (id) => request(`/knowledge/memories/${id}`, { method: "DELETE" }),

  adminLogin: (email, password) =>
    request("/admin/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  adminStatus: () =>
    request("/admin/status", { headers: { Authorization: `Bearer ${localStorage.getItem("aurum_admin_token")}` } }),
  startAi: () =>
    request("/admin/start-ai", { method: "POST", headers: { Authorization: `Bearer ${localStorage.getItem("aurum_admin_token")}` } }),
};
