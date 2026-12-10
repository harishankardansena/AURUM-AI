# AURUM AI

A full-stack, uncensored AI assistant powered by **Aurum 4B** on **Kaggle Dual T4 GPUs** (with automatic **Gemini** fallback), **FastAPI + MongoDB Atlas** backend, **RAG & Long-Term Memory**, and a responsive **React + Vite PWA** frontend.

---

## Architecture

- **AI Engine (`aurum-ai/`)**: Runs `2Beyes/Aurum-4B-Uncensored-GGUF` on Kaggle Dual T4 GPUs via Ollama + FastAPI + ngrok, with a 5-minute idle auto-shutdown watchdog to preserve GPU quota.
- **Backend (`AURUM/backend/`)**: FastAPI + MongoDB Atlas (`motor`) with JWT authentication, chat history, automatic memory, document RAG, live web/Reddit search, and a protected `/admin` control API.
- **Frontend (`AURUM/frontend/`)**: Responsive React + Vite PWA (Desktop, Mac, Mobile, iOS) with Dark/Light mode, word-by-word streaming UI, RAG manager, and a separate `/admin` dashboard.

---

## Project Structure

```text
AURUM-AI/
├── aurum-ai/                 # Kaggle Dual T4 inference notebook & metadata
├── AURUM/
│   ├── backend/              # FastAPI + MongoDB Atlas + RAG + Web Search
│   └── frontend/             # React + Vite PWA (served as SPA)
└── README.md
```

---

## Quick Start (Local)

### 1. Backend
```bash
cd AURUM/backend
pip install -r requirements.txt
cp .env.example .env   # Fill in MongoDB, JWT, Ngrok, Admin & Gemini keys
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd AURUM/frontend
npm install
npm run dev
```

Open `http://localhost:5173` for the chat app, or `http://localhost:5173/admin` for the Admin panel.

---

## Deploy on Render (Single Web Service)

- **Build Command:** `pip install -r AURUM/backend/requirements.txt`
- **Start Command:** `cd AURUM/backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Environment Variables:** Set `MONGODB_URI`, `MONGODB_DB`, `JWT_SECRET`, `AI_ENGINE_URL`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `KAGGLE_API_TOKEN`, and `GEMINI_API_KEY`.

---

## Developer

Created by **Harishankar Dansena** — [Portfolio](https://harishankardansena.github.io/)
