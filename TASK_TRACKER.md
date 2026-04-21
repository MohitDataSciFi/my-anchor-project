# 🔱 ANCHOR — Master Task Tracker

> **How to use this file:**
> If your token/session runs out, open a NEW conversation and paste this message:
>
> ```
> I'm building the Anchor project at:
> c:\Users\mohit.sharma1287\OneDrive - PSI\Desktop\bot2\test1
>
> Read the master task tracker at:
> c:\Users\mohit.sharma1287\OneDrive - PSI\Desktop\bot2\test1\TASK_TRACKER.md
>
> Continue from where we left off. Pick up the next unchecked item.
> ```
>
> The AI will read this file, understand what's done and what's pending, and continue.

---

## Legend
- `[x]` = Completed
- `[/]` = In Progress (partially done)
- `[ ]` = Not Started
- `[S]` = Skipped (will do later)

---

## PHASE 0 — Scaffolding ✅ COMPLETE

### Root Config
- [x] `.gitignore`
- [x] `.env.example` (template with all vars)
- [x] `.env` (actual keys: 10 Groq, 1 DeepSeek, 1 Gemini, 1 Pinecone + Fernet key)
- [x] `README.md`
- [x] `docker-compose.yml` (Postgres, Redis, API, Worker, Beat, Web)
- [x] `vercel.json` + `railway.json`

### Backend Core (`api/core/`)
- [x] `config.py` — Pydantic Settings, comma-separated key parsing
- [x] `database.py` — Async SQLAlchemy engine + session factory
- [x] `security.py` — JWT, Fernet, magic links, key hashing
- [x] `dependencies.py` — `get_current_user` FastAPI dependency

### Data Models (`api/models/`) — 25+ tables
- [x] `enums.py` — 16 enum types (TaskStatus, EnergyLevel, StudyTopicStatus, etc.)
- [x] `user.py` — User with magic_link fields, wip_limit
- [x] `project.py` — Project with status
- [x] `task.py` — Task with `outcome NOT NULL`, TaskDependency
- [x] `note.py` — Note, NoteLink, Flashcard (SM-2)
- [x] `study.py` — StudyTopic (3-level self-ref), StudyContent, StudySession, TopicTaskLink
- [x] `capture.py` — Raw captures from any channel
- [x] `conversation.py` — Conversation + Message
- [x] `integration.py` — OAuth tokens (Fernet encrypted)
- [x] `meeting.py` — Meeting + MeetingActionItem
- [x] `career.py` — Lesson, StatusReport, Standup, ReadingQueueItem
- [x] `focus.py` — FocusSession, Interruption, UserQuietHours, UserVacation
- [x] `notification.py` — Event (audit), Nudge (scheduled)
- [x] `llm.py` — LLMKey (health), LLMCall (audit log)
- [x] `__init__.py` — imports all models for Alembic discovery

### Schemas (`api/schemas/`)
- [x] `auth.py` — MagicLinkRequest/Response, TokenResponse, UserResponse
- [x] `task.py` — TaskCreate (outcome required), TaskUpdate, TaskCloseRequest
- [x] `llm.py` — LLMKeyHealth, LLMProviderHealth, LLMCallLog

### Services (`api/services/`)
- [x] `llm_router.py` — Full LLM Router with KeyPool, OpenAI-compatible + Gemini providers, fallback chain
- [x] `auth_service.py` — Magic link generation + verification

### Routes (`api/routers/`)
- [x] `auth.py` — POST /auth/magic-link, POST /auth/verify, GET /auth/me
- [x] `health.py` — GET /health
- [x] `llm_settings.py` — GET /settings/llm (key health traffic lights)

### App Entry
- [x] `main.py` — FastAPI app with CORS, request ID middleware, structured logging, lifespan events

### Alembic
- [x] `alembic.ini` + `alembic/env.py` + `alembic/script.py.mako`
- [x] `alembic/versions/.gitkeep`

### Workers (`api/worker/`)
- [x] `celery_app.py` — Celery config with Beat schedule (stubs for all agents)
- [x] `tasks/llm_tasks.py` — Daily LLM key counter reset

### Frontend (`web/`)
- [x] Next.js 16 initialized (TypeScript, Tailwind, App Router)
- [x] Dependencies installed (zustand, tanstack-query, cmdk, lucide-react, clsx, tailwind-merge, class-variance-authority)
- [x] `globals.css` — Design tokens, dark theme, glass cards, animations, status badges
- [x] `layout.tsx` — Root layout with dark mode, Inter font, sidebar, command palette
- [x] `components/layout/sidebar.tsx` — Collapsible sidebar with 13 nav items
- [x] `components/layout/command-palette.tsx` — ⌘K command palette with fuzzy search
- [x] `lib/utils.ts` — cn() Tailwind merge utility
- [x] `lib/api.ts` — API client with JWT auth + SSE streaming
- [x] `lib/store.ts` — Zustand stores (auth persisted, UI state)
- [x] `public/manifest.json` — PWA manifest

### Frontend Pages (all 15)
- [x] `/` — Home/Today (stats, top 3, quick capture bar)
- [x] `/inbox` — Inbox (empty state)
- [x] `/tasks` — Tasks (list/kanban/DAG toggle stub)
- [x] `/notes` — Notes (stub)
- [x] `/study` — Study Library (topic cards with progress)
- [x] `/reading` — Reading Queue (stub)
- [x] `/standup` — Standup (yesterday/today/blockers form)
- [x] `/meetings` — Meetings (stub)
- [x] `/career` — Career Log (stub)
- [x] `/focus` — Focus (stub)
- [x] `/flashcards` — Flashcards (stub)
- [x] `/analytics` — Analytics (chart placeholders)
- [x] `/settings` — Settings (card links)
- [x] `/settings/llm` — LLM Key Health (traffic lights per provider)
- [x] `/login` — Login (magic link form)

### Dockerfiles
- [x] `api/Dockerfile` — Python 3.11-slim
- [x] `web/Dockerfile` — Node 20-alpine

### Seed & Docs
- [x] `scripts/seed.py` — Demo user + 5 tasks + 3 notes + 2 study topics with content
- [x] `docs/RUNBOOK.md` — OAuth setup for all 9 integrations + deployment guide

### Verification
- [x] `npm run build` — 0 errors, 15 pages
- [x] Dev server at localhost:3000 — all routes 200
- [ ] `docker compose up` — needs Docker running
- [ ] `/health` endpoint — needs Postgres running
- [ ] `python scripts/seed.py` — needs Postgres running

---

## PHASE 1 — MVP ✅ COMPLETE

### 1.1 Capture Service
- [x] `api/services/capture_service.py` — accepts raw input, stores in `captures`, triggers classification
- [x] `api/routers/captures.py` — POST /captures (web quick-add), GET /captures/inbox
- [x] Auto-classification via `capture.classify` LLM task type
- [x] Context detection (infer project from content)
- [x] Frontend: wire up quick-capture bar on Home page to POST /captures

### 1.2 Clarifier Agent
- [x] `api/services/clarifier_agent.py` — conversational agent using `clarify.question`
- [x] Asks 3-5 follow-up questions
- [x] Extracts: outcome, deadline, energy_required, first_sub_task, blockers
- [x] Rejects vague items without Definition of Done
- [x] `api/routers/clarifier.py` — POST /clarifier/start, POST /clarifier/respond
- [x] Frontend: `/inbox` — tap capture to open clarifier chat
- [x] Frontend: full-screen clarifier chat with LLM responses
- [x] "Create task?" button showing structured preview after clarification

### 1.3 Task CRUD + Dashboard
- [x] `api/services/task_service.py` — full CRUD, WIP enforcement, stale detection
- [x] `api/routers/tasks.py` — GET/POST/PUT/DELETE /tasks, GET /tasks/today (top 3)
- [x] WIP limit enforcement (reject new `doing` if >5 active)
- [x] Frontend: Tasks page — list view with status filters
- [x] Frontend: Home page — connect to real API data (stats, top 3, quick-capture)
- [x] Frontend: Task detail view (standalone `/tasks/[id]` page with edit, status actions, DoD, timeline, close-the-loop)

### 1.4 Close-the-Loop Gate
- [x] POST /tasks/{id}/close — requires `lesson` payload
- [x] If lesson empty → return 409 with prompt
- [x] On close: create `lessons` row + linked note
- [x] Frontend: close-the-loop modal when clicking "Mark done"
- [x] Skip allowed only with reason (logged)
- [x] Upsert lesson to RAG (auto-triggered via Celery on close_task)

### 1.5 Daily Standup Flow
- [x] `api/services/standup_service.py` — daily standup CRUD
- [x] GET /standups/today — returns AI prompt via `standup.prompt` LLM
- [x] PUT /standups/today — save answers
- [x] Frontend: wire up /standup page to API with AI prompt display
- [x] Auto-detect task status updates from answers (LLM `standup.analyze` extracts status changes)
- [x] Auto-create blocker items (extracted blockers → Capture with `channel=standup`)

### 1.6 RAG (Pinecone)
- [x] `api/services/rag_service.py` — chunk, embed (Gemini), upsert to Pinecone
- [x] `scripts/create_pinecone_indexes.py` — create notes/tasks/captures indexes
- [x] `api/worker/tasks/rag_tasks.py` — Celery tasks: index_note, index_lesson, delete_note_index (with retry)
- [x] `api/services/note_service.py` — Note CRUD with auto RAG indexing on create/update/delete
- [x] `api/routers/notes.py` — full CRUD + hybrid search endpoint (POST /notes/search)
- [x] Index notes on create/update (auto-trigger via Celery)
- [x] Auto-index lessons on task close (fires both lesson + note indexing)
- [x] Retrieval with hybrid search (0.7 vector + 0.3 keyword, merged + re-ranked)
- [x] Frontend: Notes page — card grid, detail view, create/edit modal, semantic search

### 1.7 Notification Service + Telegram Bot
- [x] `api/services/notification_service.py` — dispatch via Telegram/WhatsApp/Email
- [x] `api/services/focus_service.py` — quiet hours + vacation mode checks
- [x] `worker/tasks/agent_tasks.py` — morning brief, evening shutdown, stale detection
- [x] Morning brief (8 AM IST) — top 3 + stats + stale warning
- [x] Evening shutdown (7 PM IST) — "what moved today?"
- [x] Stale detection (nightly) — auto-flag tasks untouched >5 days
- [x] All notifications pass through `focus_service.should_send()`
- [x] `api/routers/telegram_webhook.py` — bidirectional: incoming → capture + /start /help /status commands
- [x] `api/routers/whatsapp_webhook.py` — bidirectional via Twilio webhook + TwiML responses

### 1.8 Quiet Hours + Vacation Mode
- [x] `api/routers/focus.py` — CRUD for quiet hours + vacation toggle
- [x] Frontend: Focus page — quiet hours time picker, vacation toggle with return date
- [x] On vacation end: `vacation_check` Celery task (7:30 AM IST) → auto-end + welcome-back summary

---

## PHASE 2 — Core Loop Complete

### 2.1 WhatsApp + Email Channels
- [x] WhatsApp bot (Twilio SDK) — `api/routers/whatsapp_webhook.py` (built in Phase 1)
- [x] Email inbox (Resend inbound) — `api/routers/email_webhook.py` (inbound → capture + auto-classify)
- [x] Bidirectional on both channels — Telegram/WhatsApp/Email all route through capture_service

### 2.2 Task Decomposition Engine
- [x] Epic → sub-tasks → daily actions via `task.decompose` (DeepSeek) — `POST /tasks/{id}/decompose`
- [x] DAG dependencies — `TaskDependency` records created from LLM `depends_on` output
- [x] "Next best action" recommender — `GET /tasks/next-action` (priority + unblocked filter)

### 2.3 Stale Detection + Nudges + Blocker Escalation
- [x] Nightly Celery job: flag tasks untouched >N days — enhanced `stale_detection` in `agent_tasks.py`
- [x] Stale alerts via notification channels — Telegram alerts with stale task list
- [x] Blocker escalation: blocked >3 days → nudge — auto-sends escalation message
- [x] For `waiting_on` a person → draft follow-up message — detects "waiting on/for" in description

### 2.4 Notes + AI Expander
- [x] Notes CRUD + markdown editor — existed from Phase 1
- [x] AI expand via `note.expand` (Gemini) — `POST /notes/{id}/expand` + `note_expander.py`
- [x] Backlinks & auto-tags — `GET /notes/{id}/backlinks` + `POST /notes/{id}/auto-tag`
- [x] Task-linked notes auto-created — existed from Phase 1 close-the-loop

### 2.5 Study Library — Basic
- [x] `api/services/study_service.py` — CRUD for topics/sub-topics/content
- [x] Timer endpoints (start/stop) — `POST /study/sessions/start`, `POST /study/sessions/{id}/stop`
- [x] Manual session entry — `POST /study/sessions/manual`
- [x] Progress computation (parent = avg of children) — `GET /study/topics/{id}/progress`
- [x] Frontend: wire Study Library to real API — replaced mock data with live `/study/topics` + `/progress`
- [x] Frontend: Topic Detail + Sub-topic Detail pages — `web/src/app/study/[topicId]/page.tsx`
- [x] Frontend: Study Session timer overlay — floating timer with live counter, start/stop controls

### 2.6 Weekly Review + Learning Digest
- [x] Weekly review agent (Celery Beat) — `weekly_review` task, Sunday 6 PM IST
- [x] `api/services/digest_service.py` — weekly learning digest
- [x] Context packs on task open — `GET /tasks/{id}/context`


---

## PHASE 3 — Integrations + Study AI ✅ COMPLETE

### 3.1 Integrations
- [x] GitHub (commits → task links, PR → auto-close) — `services/integration_service.py` + `routers/integrations.py`
- [x] Google Calendar (auto-block + meeting pre-briefs) — `sync_google_calendar()` with OAuth token
- [x] Gmail (email-to-task) — `process_gmail_to_task()` → capture_service classification
- [x] Slack bot (deep-work status integration) — `update_slack_status()` via Slack API

### 3.2 Study AI Modes
- [x] Quiz me (Socratic questions) — `POST /study/topics/{id}/ai/quiz`
- [x] Teach me (explains using your notes) — `POST /study/topics/{id}/ai/teach`
- [x] Expand topic (suggest sub-topics) — `POST /study/topics/{id}/ai/expand`
- [x] Summarize (1-page cheat sheet) — `POST /study/topics/{id}/ai/summarize`
- [x] Generate practice tasks — `POST /study/topics/{id}/ai/practice`

### 3.3 Study Intelligence
- [x] Auto-index study content to Pinecone — `study_content_index` Celery task (nightly)
- [x] Neglect detection (14+ days) + streak tracker — `study_neglect_scan` Celery task
- [x] Reading Queue with "Walk me through it" flow — `services/reading_service.py` + `routers/reading.py`

### 3.4 Meeting + Status + Error Tools
- [x] Meeting action-item extractor (transcript → tasks) — `POST /meetings/{id}/extract`
- [x] Weekly status report generator (Friday draft) — `POST /meetings/tools/status-report`
- [x] Error log analyzer (paste trace → diagnosis + past lessons) — `POST /meetings/tools/analyze-error`

---

## PHASE 4 — Intelligence & Career ✅ COMPLETE

### 4.1 Behavioral Intelligence
- [x] Pattern detection ("you drop tasks after day 3...") — `services/behavior_service.py` → `GET /analytics/patterns`
- [x] Energy-based planning (morning check-in) — `POST /analytics/energy-plan`
- [x] Cognitive-load monitor — `GET /analytics/cognitive-load`

### 4.2 Flashcards + Spaced Repetition
- [x] SM-2 review engine scoped per topic — `services/flashcard_service.py` + `routers/flashcards.py`
- [x] Auto-generation from pasted content — `POST /flashcards/generate`

### 4.3 Advanced Integrations
- [x] Jira 2-way sync — `POST /integrations/jira/sync` (pull issues + push done)
- [x] Notion import/export — `POST /integrations/notion/import` + `POST /integrations/notion/export`

### 4.4 Digests & Career
- [x] Monthly Historian agent — `monthly_historian` Celery task (1st Sunday of month)
- [x] Career Log (auto-built brag doc) — `GET /career/brag-doc`
- [x] Quarterly summary + interview-prep mode — `GET /career/interview-prep`
- [x] Interruption log + focus analytics — `GET /career/focus-analytics`

### 4.5 Full Analytics Dashboard
- [x] Completion rate, task aging, focus hours — `GET /analytics/dashboard`
- [x] Study heatmap + confidence trajectory — included in dashboard response
- [x] LLM key health panel (live from API) — `GET /analytics/llm-health`

---

## Architecture Reference

```
anchor/
├── api/                 # FastAPI backend (Python 3.11)
│   ├── core/            # Config, DB, security, dependencies
│   ├── models/          # SQLAlchemy ORM (25+ tables)
│   ├── schemas/         # Pydantic v2 request/response
│   ├── services/        # Business logic (9 services)
│   │   ├── llm_router.py         # Multi-key LLM routing
│   │   ├── capture_service.py    # Raw input + LLM classification
│   │   ├── clarifier_agent.py    # Conversational task clarifier
│   │   ├── task_service.py       # CRUD + WIP + close-the-loop + RAG trigger
│   │   ├── note_service.py       # CRUD + auto RAG indexing
│   │   ├── standup_service.py    # Daily standup + AI prompts
│   │   ├── rag_service.py        # Gemini embeddings + Pinecone client
│   │   ├── notification_service.py  # Telegram/WhatsApp/Email dispatch
│   │   └── focus_service.py      # Quiet hours + vacation gate
│   ├── routers/         # API endpoints (8 routers)
│   │   ├── auth.py, health.py, llm_settings.py
│   │   ├── captures.py, tasks.py, clarifier.py
│   │   ├── standups.py, focus.py, notes.py
│   ├── worker/          # Celery tasks + beat schedule
│   │   ├── celery_app.py         # Beat config (3 active schedules)
│   │   └── tasks/
│   │       ├── llm_tasks.py      # Daily key counter reset
│   │       ├── agent_tasks.py    # Morning brief, evening shutdown, stale detection
│   │       └── rag_tasks.py      # index_note, index_lesson, delete_note_index
│   ├── alembic/         # DB migrations
│   ├── main.py          # FastAPI entry point
│   └── Dockerfile
├── web/                 # Next.js 16 frontend (TypeScript)
│   ├── src/app/         # App Router pages (16 routes)
│   │   ├── page.tsx              # Home (stats + top 3 + quick-capture)
│   │   ├── inbox/page.tsx        # Inbox + clarifier chat
│   │   ├── tasks/page.tsx        # Task list with filters
│   │   ├── tasks/[id]/page.tsx   # Task detail (edit, actions, close-the-loop)
│   │   ├── standup/page.tsx      # Daily standup + AI prompt
│   │   ├── focus/page.tsx        # Quiet hours + vacation mode
│   │   ├── notes/, study/, reading/, etc.
│   │   └── settings/llm/page.tsx # LLM key health
│   ├── src/components/  # Sidebar, command palette
│   ├── src/lib/         # API client, auth store
│   └── Dockerfile
├── scripts/             # Seed script + Pinecone index creator
├── shared/              # Constants
├── docs/                # RUNBOOK
├── docker-compose.yml
├── .env                 # API keys (gitignored)
└── .env.example         # Template
```

## Key API Endpoints (all implemented)

### Auth & Health
- `GET  /health` — app + LLM provider status
- `POST /auth/magic-link` — send magic link email
- `POST /auth/verify` — verify token, get JWT
- `GET  /auth/me` — current user

### Captures & Clarifier
- `POST /captures` — quick-add with LLM auto-classification
- `GET  /captures/inbox` — unclarified captures list
- `POST /clarifier/start` — start clarification conversation
- `POST /clarifier/respond` — continue clarification

### Tasks
- `POST /tasks` — create (requires outcome/DoD)
- `GET  /tasks` — list with status/project filters
- `GET  /tasks/today` — top 3 focus tasks + WIP + stats
- `GET  /tasks/stats` — closure rate, status counts
- `GET  /tasks/{id}` — single task detail
- `PUT  /tasks/{id}` — update (WIP limit enforced)
- `POST /tasks/{id}/close` — close-the-loop (lesson + note + RAG)
- `DELETE /tasks/{id}` — hard delete

### Notes
- `POST /notes` — create (auto RAG index)
- `GET  /notes` — list with filters
- `GET  /notes/{id}` — single note
- `PUT  /notes/{id}` — update (re-index)
- `DELETE /notes/{id}` — delete (remove from RAG)
- `POST /notes/search` — semantic search via Pinecone

### Standup & Focus
- `GET  /standups/today` — today's standup + AI prompt
- `PUT  /standups/today` — save answers
- `GET  /focus/quiet-hours` — get settings
- `PUT  /focus/quiet-hours` — set quiet hours
- `PUT  /focus/vacation` — toggle vacation mode

### Settings
- `GET  /settings/llm` — LLM key health (traffic lights)

## LLM Keys Status
- Groq: 10 keys configured (round-robin)
- DeepSeek: 1 key
- Gemini: 1 key (also used for embeddings)
- Pinecone: 1 key (serverless)

