# 🔱 Anchor — Personal Work OS for Data People

> A chat-first workspace that captures everything, clarifies with AI, forces closure, and pings you so nothing falls through the cracks.

## Quick Start (Local Dev)

```bash
# 1. Clone and configure
cp .env.example .env
# Edit .env with your API keys

# 2. Start everything
docker compose up

# 3. Open
# Frontend: http://localhost:3000
# API:      http://localhost:8000
# API Docs: http://localhost:8000/docs
```

## Architecture

```
anchor/
├── web/          # Next.js 14 (App Router) + TypeScript + Tailwind + shadcn/ui
├── api/          # FastAPI + SQLAlchemy 2.0 + Alembic
├── worker/       # Celery + Celery Beat (background jobs)
├── shared/       # Shared constants
├── scripts/      # Seed data, utilities
└── docs/         # Runbook, guides
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14, TypeScript, Tailwind, shadcn/ui, Zustand, TanStack Query |
| Backend | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0 |
| Database | PostgreSQL + Alembic migrations |
| Vector DB | Pinecone (768-dim, Gemini embeddings) |
| Cache/Queue | Redis |
| Workers | Celery + Celery Beat |
| LLM | Groq, DeepSeek, Gemini (multi-key rotation) |
| Storage | Cloudflare R2 (S3-compatible) |

## Development Phases

- **Phase 0** ✅ Scaffolding, auth, LLM router, DB schema, Docker
- **Phase 1** 🔲 Capture, clarifier, task CRUD, Telegram, daily messages
- **Phase 2** 🔲 WhatsApp, email, decomposition, notes, study library
- **Phase 3** 🔲 GitHub, Calendar, Gmail, Slack, study AI, meetings
- **Phase 4** 🔲 Patterns, flashcards, career log, analytics

## Three Rules

1. **Capture is free, closure is forced.** Dump anything in one second — but you can't hide from what's open.
2. **Nothing vague survives.** AI clarifier asks "what does done look like?" before accepting.
3. **WIP is capped.** No more than 5 active items. Period.

## License

Private — All rights reserved.
