# AURUM AI

A full-stack, uncensored AI assistant powered by **Aurum 4B** on **Kaggle Dual T4 GPUs** (with automatic **Gemini** fallback), **FastAPI + MongoDB Atlas** backend, and a responsive **React + Vite PWA** frontend.

---

## Five Core Intelligence Systems

1. **Prompt Intelligence Engine (`AURUM/ai-engine/`)**: Versioned system prompts (`v0.1`), task-specific parameter routing (`coding`, `reasoning`, `creative`, `conversation`), and a 50-case benchmark suite.
2. **Long-Term Memory Engine (`AURUM/backend/app/memory/`)**: Automatic extraction, classification (`user_profile`, `important_facts`, `project_memory`), deduplication/updating, and weighted ranking (`0.50R + 0.25I + 0.15F + 0.10C`) in MongoDB.
3. **Live Knowledge Engine (`AURUM/backend/app/knowledge/`)**: Knowledge routing (`internal` / `web` / `rag` / `both`), multi-format document reader (PDF, DOCX, XLSX, CSV, TXT, MD), DuckDuckGo + Reddit live web search, and structured citations.
4. **Tool Intelligence Engine (`AURUM/backend/app/tools/`)**: Deterministic calculator (arithmetic, percentages, averages) and isolated Python sandbox with permission checks and 5s timeouts.
5. **Reliability Engine (`AURUM/backend/app/reliability/`)**: Citation URL verification, uncertainty detection, and `accept` / `qualify` / `revise` decision control.

---

## Project Structure

```text
AURUM-AI/
├── aurum-ai/                 # Kaggle Dual T4 inference notebook & metadata
├── Aurum_Image_AI/           # Colab Vision Engine notebook
├── AURUM/
│   ├── ai-engine/            # Prompt Intelligence, profiles & benchmarks
│   ├── backend/              # FastAPI + MongoDB Atlas + 5-system pipeline
│   └── frontend/             # React + Vite PWA (Dark/Light, /admin)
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
