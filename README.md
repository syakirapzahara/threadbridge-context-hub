# ThreadBridge

**Cross-AI Shared Context & Memory Hub** — a developer-focused workspace that unifies scattered conversations from ChatGPT, Claude, Gemini, and local sessions into structured, conflict-aware project memory and token-efficient handoff prompts.

## Problem & Solution

Developers routinely switch across AI models or start fresh chats mid-project, forcing them to either re-explain architecture from scratch or copy-paste long transcripts that waste tokens and re-introduce outdated decisions.

**ThreadBridge** solves this with four core capabilities:
1. **Multi-Workspace Project Memory** — Separate memory vaults per project or topic.
2. **Cross-AI Chat Ingestion** — Paste raw logs or upload `.txt`, `.md`, `.json` (OpenAI/Claude/ChatGPT exports), or `.pdf` files.
3. **Structured Extraction & Conflict/Supersede Detection** — Extracts **Decisions**, **Preferences**, **Facts**, and **Open Tasks**, and automatically marks revised technical decisions (e.g., *MySQL → SQL Server*) as `superseded` via a self-referencing audit trail (`superseded_by_id`) with 1-click restore.
4. **TF-IDF Retrieval & 1-Click Handoff Pack** — Ranks only active relevant memories using smoothed TF-IDF + Cosine Similarity + pin/category boosts, compiles a compact Handoff Prompt with estimated token savings, and exports to **Markdown**, **JSON**, or **Excel (`.xlsx`)**. Includes a zero-API-key **Local Deterministic Chat** mode plus optional BYOK (**Gemini** / **OpenRouter**) with automatic fallback.

---

## Architecture

```text
threadbridge-context-hub/
├── backend/
│   ├── app/
│   │   ├── core/          # Settings (pydantic-settings), SQLAlchemy SQLite engine, seed data
│   │   ├── models/        # 5 relational ORM tables (Workspace, Contribution, MemoryItem, HandoffPack, ChatMessage)
│   │   ├── schemas/       # Pydantic v2 request/response DTOs
│   │   ├── repositories/  # Isolated database queries
│   │   ├── services/      # Business orchestration (ingestion, memory, handoff, export, chat)
│   │   ├── engines/       # Pure-Python NLP/retrieval engines (parser, extractor, conflict_detector, TF-IDF retriever, handoff_builder)
│   │   └── routers/       # Thin FastAPI HTTP endpoints (/api/v1/...)
│   └── tests/             # pytest unit & end-to-end integration tests (SQLite in-memory)
│
└── frontend/
    └── src/
        ├── app/           # Application shell & navigation
        ├── shared/        # Typed API client, TypeScript contracts, semantic badges
        └── features/      # workspaces, memory-board, ingestion, handoff, chat
```

### Key Engineering Decisions
- **Layered Backend (`Router → Service → Repository`)**: Decouples HTTP handling, business logic, and SQLAlchemy persistence for clean testability and straightforward migration to PostgreSQL.
- **Pure-Python Context Engine (`app/engines/`)**: Zero coupling to FastAPI or SQLite; implements **Strategy Pattern** (`BaseMemoryExtractor`) and textbook **Smoothed TF-IDF + Cosine Similarity** using the Python standard library so the app runs deterministically with zero API key or quota failures.
- **Audit Trail via Self-Referencing FK**: Superseded decisions are never silently deleted—`memory_items.superseded_by_id` preserves decision history and prevents outdated choices from leaking into Handoff Packs.

---

## REST API Overview (`/api/v1`)

| Group | Method & Endpoint | Description |
|---|---|---|
| Health | `GET /health` | Service & version status |
| Workspaces | `GET / POST /workspaces`, `GET / PATCH / DELETE /workspaces/{id}` | Manage project workspaces |
| Ingestion | `POST /workspaces/{id}/contributions/ingest`, `POST /.../upload`, `GET /.../contributions` | Parse text/files, extract memories, detect conflicts |
| Memories | `GET / POST /workspaces/{id}/memories`, `PATCH / DELETE /memories/{id}`, `POST /memories/{id}/resolve-conflict` | Manage memory cards & restore superseded conflicts |
| Handoff & Export | `POST /workspaces/{id}/handoff`, `GET /workspaces/{id}/handoffs`, `GET /workspaces/{id}/export?format=md\|json\|xlsx` | Generate TF-IDF handoff prompt & export workspace |
| Chat | `GET / POST /workspaces/{id}/chat` | Grounded local deterministic chat or optional BYOK (Gemini/OpenRouter) |

---

## Local Development (Windows)

### 1. Backend (FastAPI + SQLite)
```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
- Swagger UI: `http://127.0.0.1:8000/docs`
- Initial realistic workspaces are seeded automatically when the database is empty.

### 2. Frontend (React + TypeScript + Vite + Tailwind CSS)
```cmd
cd frontend
npm install
npm run dev
```
- Web App: `http://localhost:5173`

### 3. Running Automated Tests
```cmd
cd backend
.venv\Scripts\activate
pytest -v
```

---

## Tech Stack
- **Backend:** Python, FastAPI, SQLAlchemy 2.0, SQLite, Pydantic v2, `pypdf`, `openpyxl`, `pytest`, `httpx`
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons
