# ThreadBridge

**Cross-AI Shared Context & Memory Hub** — a developer-focused workspace that unifies context across ChatGPT, Gemini, Claude, and local sessions into structured, conflict-aware project memory and token-efficient handoff prompts.

## Architecture

```text
threadbridge/
├── backend/    # Python + FastAPI + SQLAlchemy (SQLite) + Pydantic + pytest
└── frontend/   # React + TypeScript + Vite + Tailwind CSS (coming in Stage 4)
```

### Backend Layering
- `app/routers/` — Thin HTTP endpoints (`/api/v1/...`)
- `app/services/` — Business rules and error handling
- `app/repositories/` — Database queries isolated from business logic
- `app/models/` — SQLAlchemy ORM tables
- `app/schemas/` — Pydantic request/response DTOs
- `app/engines/` — Pure Python parsing, memory extraction, conflict detection, and TF-IDF retrieval (Stage 2)

## Local Development (Backend — Stage 1)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs will be available at `http://127.0.0.1:8000/docs`.

### Running Tests

```powershell
cd backend
pytest -v
```
