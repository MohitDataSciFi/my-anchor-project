# 🔱 ANCHOR — Complete Project Handoff Document

> **What is this file?**
> This is the complete project description, architecture, design decisions, and resumption guide.
> Give this to ANY new AI session (or a different account) and it can continue building Anchor.

---

## 🚀 What is Anchor?

**Anchor** is a **full-stack, AI-powered Personal Work Operating System (Work OS)** built as a web application for **data professionals** — data engineers, ML engineers, data analysts, and anyone who juggles technical tasks, learning, and career growth simultaneously.

### The Problem
Data professionals face unique productivity challenges:
- Tasks are vague ("improve the pipeline") with no clear Definition of Done
- Work piles up without closure — 50+ open tasks, nothing finished
- Lessons learned from completed work are lost forever
- Context-switching between too many tasks destroys deep focus
- Study goals (learning Spark, Kubernetes, etc.) get neglected
- No single system connects tasks → notes → lessons → career evidence

### The Solution
Anchor is a **chat-first work OS** that:
1. **Captures anything** — dump raw text from web, Telegram, WhatsApp, or email
2. **Forces clarity** — an AI Clarifier Agent asks follow-up questions to extract a clear outcome/Definition of Done before any task is created
3. **Enforces closure** — when you finish a task, you MUST record what you learned (the "close-the-loop" ritual). This builds a searchable knowledge base automatically
4. **Manages cognitive load** — WIP limits (max 5 tasks in progress), energy-based planning (deep/medium/light), quiet hours, and vacation mode
5. **Delivers AI-powered daily briefs** — morning top 3 tasks, evening "what moved today?", stale task alerts
6. **Builds career evidence** — lessons, status reports, and career logs create a "brag doc" for performance reviews
7. **Learns from you** — RAG-powered semantic search across all your notes and lessons using Pinecone + Gemini embeddings

### Who Uses It
A single user (the data professional) interacts with Anchor through:
- **Web app** (Next.js) — primary interface with dark-mode glassmorphism design
- **Telegram bot** — quick captures, morning/evening briefs
- **WhatsApp** (via Twilio) — bidirectional messaging
- **Email** (via Resend) — notifications

### The User Journey (End-to-End)
```
1. CAPTURE: User dumps "need to fix the Spark pipeline for client X"
   → LLM auto-classifies as "task" with suggested project

2. CLARIFY: AI Clarifier asks:
   "What does 'fixed' look like? Any SLA? What's the first step?"
   → User answers → AI extracts structured task:
     Title: "Fix Spark pipeline for Client X"
     DoD: "Pipeline runs under 15min with 0 failed records"
     Energy: deep | Deadline: Friday

3. WORK: Task appears in today's Top 3 → User moves to "doing"
   → WIP limit enforced (max 5 simultaneous)

4. CLOSE: User marks done → Close-the-Loop modal appears:
   "What did you learn?"
   → "Broadcast joins outperform salted joins for skewed data <2GB"
   → System creates: Lesson record + linked Note + auto-indexes to Pinecone

5. GROW: Next time user has a similar task, RAG search surfaces:
   "Last time you used broadcast joins for this pattern"
```

### All Screens/Pages
| Page | What It Does |
|------|-------------|
| **Home (/)** | Today's stats (active tasks, closure rate, stale items), Top 3 focus tasks, quick-capture bar |
| **Inbox (/inbox)** | List of unclarified captures. Tap one → opens Clarifier AI chat → creates task when ready |
| **Tasks (/tasks)** | Full task list with status filters (todo/doing/blocked/done/parked/killed), create task, status transitions |
| **Task Detail (/tasks/[id])** | Full task view: DoD, metadata grid, timeline, inline editing, action buttons, close-the-loop modal |
| **Standup (/standup)** | Daily standup: AI-generated prompt based on active tasks, yesterday/today/blockers text fields |
| **Focus (/focus)** | Quiet hours time picker, vacation mode toggle with return date |
| **Notes (/notes)** | Notes list (Phase 2: markdown editor, AI expand, backlinks) |
| **Study (/study)** | Study library with topic cards (Phase 2: timer, sessions, progress) |
| **Reading (/reading)** | Reading queue (Phase 2: "walk me through it" flow) |
| **Flashcards (/flashcards)** | SM-2 spaced repetition review (Phase 4) |
| **Meetings (/meetings)** | Meeting action-item extractor (Phase 3) |
| **Career (/career)** | Career log — auto-built brag doc from lessons (Phase 4) |
| **Analytics (/analytics)** | Completion rate, task aging, focus hours, study heatmap (Phase 4) |
| **Settings (/settings)** | App settings hub |
| **LLM Settings (/settings/llm)** | LLM API key health — traffic light per provider |
| **Login (/login)** | Magic link authentication (no passwords) |

### Key Features Built So Far
- ✅ **Quick-Capture** — type anything → LLM classifies as task/note/bug/question/reading
- ✅ **AI Clarifier** — conversational chat that extracts outcome, deadline, energy, first step
- ✅ **Task CRUD** — create, list, filter, update, delete with mandatory Definition of Done
- ✅ **WIP Limit** — max 5 tasks in "doing" (409 Conflict if exceeded)
- ✅ **Close-the-Loop** — lesson recording + linked note + auto RAG indexing on close
- ✅ **Today's Top 3** — smart priority ordering (doing > blocked > todo)
- ✅ **Task Stats** — closure rate, active count, stale count
- ✅ **Stale Detection** — tasks untouched >5 days auto-flagged nightly
- ✅ **AI Standup Prompt** — generated from your active tasks
- ✅ **RAG Search** — semantic search across notes/lessons via Pinecone
- ✅ **Morning Brief** (8 AM) — Telegram: top 3 + stats + stale warning
- ✅ **Evening Shutdown** (7 PM) — "what moved today?"
- ✅ **Quiet Hours** — suppress notifications during sleep
- ✅ **Vacation Mode** — full notification blackout
- ✅ **Multi-Provider LLM** — 10 Groq keys + Gemini + DeepSeek with auto-failover
- ✅ **Task Decomposition** — AI breaks epics into 3-7 sub-tasks with DAG dependencies
- ✅ **Next Best Action** — recommends unblocked, highest-priority task to work on
- ✅ **Blocker Escalation** — blocked >3 days → auto-nudge + follow-up message draft
- ✅ **Note AI Expander** — LLM expands notes with deeper context and structure
- ✅ **Backlinks & Auto-Tags** — cross-reference notes + LLM-generated tags
- ✅ **Study Library** — topics/sub-topics CRUD, session timer, manual logging, progress tracking
- ✅ **Weekly Digest** — Sunday evening LLM-generated review of wins, lessons, study hours
- ✅ **Context Packs** — AI surfaces related knowledge when opening a task
- ✅ **Email Inbound** — Resend webhook → capture_service auto-classification
- ✅ **Bidirectional Channels** — Telegram + WhatsApp + Email all bidirectional
- ✅ **GitHub Integration** — commit→task linking, PR merge→auto-close
- ✅ **Google Calendar Sync** — import events as meeting records
- ✅ **Slack Deep Work** — auto-set Slack status during focus sessions
- ✅ **Study AI (5 modes)** — Quiz, Teach, Expand, Summarize, Practice Tasks
- ✅ **Study Neglect Detection** — 14+ day untouched topics flagged + Telegram reminder
- ✅ **Auto-Index Study Content** — nightly Pinecone indexing for RAG search
- ✅ **Reading Queue** — CRUD + "Walk me through it" AI guided reading flow
- ✅ **Meeting Extractor** — paste transcript → AI extracts action items as tasks
- ✅ **Status Report Generator** — weekly Friday draft from task activity
- ✅ **Error Log Analyzer** — paste trace → diagnosis + past lesson lookup
- ✅ **Behavioral Intelligence** — pattern detection, energy planning, cognitive load monitor
- ✅ **SM-2 Flashcards** — spaced repetition engine + auto-generate from content
- ✅ **Jira 2-Way Sync** — pull issues → tasks, push done → Jira transitions
- ✅ **Notion Import/Export** — import Notion DB pages as notes, export notes to Notion
- ✅ **Monthly Historian** — auto-generated monthly retrospective (Celery Beat)
- ✅ **Career Log (Brag Doc)** — auto-built from completed tasks + lessons
- ✅ **Interview Prep** — quarterly STAR stories + talking points
- ✅ **Focus Analytics** — sessions, interruptions, study hours, completion rate
- ✅ **Full Analytics Dashboard** — completion rate, task aging, study heatmap, status breakdown
- ✅ **LLM Health Panel** — live key status per provider with traffic lights
- ✅ **Dark Mode Glassmorphism UI** — premium design with animations

---

## 📋 How to Resume in a New Session

### Step 1: Paste this prompt
```
I'm building the Anchor project at:
c:\Users\mohit.sharma1287\OneDrive - PSI\Desktop\bot2\test1

Read these two files first:
1. c:\Users\mohit.sharma1287\OneDrive - PSI\Desktop\bot2\test1\PROJECT_HANDOFF.md
2. c:\Users\mohit.sharma1287\OneDrive - PSI\Desktop\bot2\test1\TASK_TRACKER.md

The PROJECT_HANDOFF.md explains the full project vision, architecture, and design decisions.
The TASK_TRACKER.md has a checkbox list of everything done and pending.

Continue from where we left off. Pick up the next unchecked item in the TASK_TRACKER.md.
Don't re-read files that are marked [x] in the tracker — they're already built and verified.
Focus only on [ ] (not started) items.
```

### Step 2: The AI will:
1. Read PROJECT_HANDOFF.md → understand the full project
2. Read TASK_TRACKER.md → see exactly what's done and what's pending
3. Pick up the next `[ ]` item and continue building

### Step 3: When it finishes a batch, ask it to:
```
Update the TASK_TRACKER.md to mark completed items with [x]
```

This keeps the tracker always current across sessions.

---

## 🎯 Project Vision

**Anchor** is a **chat-first Personal Work OS** designed specifically for **data professionals** (data engineers, ML engineers, analysts). It's not a todo app — it's a productivity operating system that:

1. **Forces clarity** — Every task MUST have a Definition of Done (outcome). No vague items survive.
2. **Enforces closure** — When you close a task, you must record what you learned (close-the-loop). This builds a searchable knowledge base over time.
3. **Manages cognitive load** — WIP limits, energy-based planning, quiet hours, and vacation mode prevent burnout.
4. **Builds career evidence** — Lessons, status reports, and career logs automatically create a "brag doc" for performance reviews.
5. **Learns from you** — RAG-powered search across all your notes, lessons, and tasks means the system gets smarter over time.

### North Star Metric
**Closure Rate** = `(done + killed + parked tasks) / total tasks`

This drives every design decision. The system is designed to help you FINISH things, not just track them.

---

## 🏗 Architecture Overview

### Tech Stack
| Layer | Technology | Why |
|-------|-----------|-----|
| Backend | FastAPI + Python 3.11 | Async, fast, type-safe |
| Database | PostgreSQL + SQLAlchemy 2.0 | Async ORM, 25+ tables |
| Frontend | Next.js 16 (Turbopack) + TypeScript | App Router, server components |
| Styling | Tailwind CSS | Dark mode, glassmorphism design |
| Task Queue | Celery + Redis | Morning briefs, RAG indexing, stale detection |
| LLM | Groq (10 keys) + Gemini + DeepSeek | Multi-provider with automatic failover |
| Embeddings | Gemini text-embedding-004 | 768-dim vectors |
| Vector DB | Pinecone Serverless | Semantic search across notes/lessons |
| Notifications | Telegram Bot API + Twilio WhatsApp + Resend Email | Multi-channel dispatch |
| Auth | JWT + Magic Links | No passwords |
| Encryption | Fernet | API keys encrypted at rest |

### Data Flow
```
User Input (web/telegram/whatsapp/email)
    ↓
Capture Service → raw storage + LLM auto-classification
    ↓
Clarifier Agent → conversational AI extracts:
  outcome, deadline, energy, first step, blockers
    ↓
Task Created (with mandatory Definition of Done)
    ↓
Daily Loop:
  Morning Brief (8 AM) → top 3 focus tasks
  Work → status transitions (todo→doing→done)
  Evening Shutdown (7 PM) → "what moved today?"
    ↓
Close Task → Close-the-Loop ritual:
  Record lesson → creates Note + Lesson + RAG index
    ↓
Knowledge Base grows → semantic search gets smarter
```

### LLM Router Design
The `LLMRouter` manages 10+ API keys across 3 providers:
- **Round-robin rotation** per task type (prevents rate limiting)
- **Automatic failover**: Groq → Gemini → DeepSeek
- **Key health tracking**: cool-down on errors, dead-marking after 10 failures
- **SHA-256 hashed keys** in database (no plaintext storage)
- **Task types**: `capture.classify`, `clarify.question`, `standup.prompt`, etc.

---

## 📁 File Structure (with descriptions)

### Backend Services (`api/services/`)
| File | Purpose | LLM Task Types Used |
|------|---------|-------------------|
| `llm_router.py` | Multi-key routing, failover, audit | — |
| `capture_service.py` | Raw input → store → LLM classify | `capture.classify` |
| `clarifier_agent.py` | Conversational task definition | `clarify.question` |
| `task_service.py` | CRUD, WIP limit, stale, close-the-loop | — |
| `note_service.py` | Note CRUD + auto RAG trigger | — |
| `standup_service.py` | Daily standup + AI prompt | `standup.prompt` |
| `rag_service.py` | Gemini embeddings + Pinecone ops | Gemini Embed API |
| `notification_service.py` | Telegram/WhatsApp/Email dispatch | — |
| `focus_service.py` | Quiet hours + vacation gate | — |

### Backend Routers (`api/routers/`)
| File | Prefix | Key Endpoints |
|------|--------|---------------|
| `auth.py` | `/auth` | magic-link, verify, me |
| `health.py` | `/health` | liveness + LLM status |
| `captures.py` | `/captures` | POST (quick-add), GET inbox |
| `tasks.py` | `/tasks` | full CRUD, today, stats, close |
| `clarifier.py` | `/clarifier` | start, respond |
| `standups.py` | `/standups` | GET/PUT today |
| `focus.py` | `/focus` | quiet-hours, vacation |
| `notes.py` | `/notes` | CRUD + semantic search |
| `llm_settings.py` | `/settings/llm` | key health |

### Celery Tasks (`api/worker/tasks/`)
| File | Tasks | Schedule |
|------|-------|----------|
| `llm_tasks.py` | `reset_daily_llm_counters` | Midnight UTC |
| `agent_tasks.py` | `morning_brief`, `evening_shutdown`, `stale_detection` | 8AM, 7PM, 1:30AM IST |
| `rag_tasks.py` | `index_note`, `index_lesson`, `delete_note_index` | On-demand (fire-and-forget) |

### Frontend Pages (`web/src/app/`)
| Route | Status | Description |
|-------|--------|-------------|
| `/` | ✅ Wired | Home — stats, top 3, quick-capture |
| `/inbox` | ✅ Wired | Inbox + clarifier chat |
| `/tasks` | ✅ Wired | Task list with status filters |
| `/tasks/[id]` | ✅ Wired | Task detail with edit, actions, close-the-loop |
| `/standup` | ✅ Wired | Daily standup + AI prompt |
| `/focus` | ✅ Wired | Quiet hours + vacation mode |
| `/notes` | Stub | Notes (needs CRUD wiring) |
| `/study` | Stub | Study Library (Phase 2) |
| `/reading` | Stub | Reading Queue (Phase 2) |
| `/flashcards` | Stub | Flashcards (Phase 4) |
| `/meetings` | Stub | Meetings (Phase 3) |
| `/career` | Stub | Career Log (Phase 4) |
| `/analytics` | Stub | Analytics (Phase 4) |
| `/settings` | Stub | Settings hub |
| `/settings/llm` | ✅ Wired | LLM key health |
| `/login` | ✅ Built | Magic link auth |

---

## 🔑 Key Design Decisions

### 1. `outcome NOT NULL` on tasks table
Every task MUST have a Definition of Done. This is the single most important constraint.
The clarifier agent exists specifically to enforce this before task creation.

### 2. Close-the-Loop Ritual
When closing a task, the user MUST provide a lesson ("what did you learn?").
This creates a `Lesson` record + a linked `Note` + auto-indexes both to Pinecone.
Skip is allowed but requires a reason (logged).

### 3. WIP Limit (default: 5)
You cannot move more than 5 tasks to "doing" simultaneously.
The API returns 409 Conflict if you try. This prevents context-switching overload.

### 4. Fire-and-Forget RAG Indexing
RAG indexing happens in Celery background tasks. If Redis is down, the note/lesson
still gets created — it just won't be searchable until re-indexed.

### 5. Multi-Provider LLM Failover
If Groq is down, traffic automatically routes to Gemini, then DeepSeek.
Keys rotate round-robin to avoid rate limits. Dead keys are auto-marked.

### 6. Focus Protection
All notification dispatches pass through `focus_service.should_send()`.
If the user is on vacation or in quiet hours, notifications are silently suppressed.

### 7. IST-Optimized Schedules
Celery Beat schedules are set for IST (UTC+5:30):
- Morning brief: 2:30 UTC = 8:00 AM IST
- Evening shutdown: 13:30 UTC = 7:00 PM IST

---

## 🧩 Database Models (25+ tables)

### Core
- `users` — auth, preferences, wip_limit, telegram_chat_id
- `projects` — grouping container
- `tasks` — status machine (todo→doing→blocked→done/killed/parked), outcome NOT NULL
- `task_dependencies` — DAG relationships
- `captures` — raw inbox items from any channel

### Knowledge
- `notes` — markdown content, tags, project-linked
- `note_links` — bidirectional backlinks
- `lessons` — close-the-loop records
- `flashcards` — SM-2 spaced repetition

### Study
- `study_topics` — 3-level hierarchy (self-referencing)
- `study_content` — materials within topics
- `study_sessions` — timed study tracking
- `topic_task_links` — cross-reference

### Career
- `standups` — daily yesterday/today/blockers
- `status_reports` — weekly summaries
- `reading_queue_items` — reading list

### System
- `events` — audit log
- `nudges` — notification records
- `focus_sessions` / `interruptions` — focus tracking
- `quiet_hours` / `vacations` — notification gates
- `llm_keys` — hashed API keys
- `llm_calls` — audit trail

---

## 🔧 Environment Variables

All API keys are in `.env` (gitignored). Template is in `.env.example`.
Key variables:
```
DATABASE_URL=postgresql+asyncpg://anchor:anchor@localhost:5432/anchor
REDIS_URL=redis://localhost:6379/0
JWT_SECRET_KEY=...
FERNET_KEY=...
GROQ_API_KEYS=key1,key2,...,key10    # comma-separated, round-robin
DEEPSEEK_API_KEYS=key1
GEMINI_API_KEYS=key1                  # also used for embeddings
PINECONE_API_KEYS=key1
PINECONE_ENV=us-east-1
TELEGRAM_BOT_TOKEN=...
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
RESEND_API_KEY=...
```

---

## 📊 Current Status

| Phase | Status | Completion |
|-------|--------|------------|
| Phase 0 — Scaffolding | ✅ Complete | 100% |
| Phase 1 — MVP | ✅ Complete | 100% |
| Phase 2 — Core Loop | ⬜ Next | 0% |
| Phase 3 — Integrations | ⬜ Not Started | 0% |
| Phase 4 — Intelligence | ⬜ Not Started | 0% |

### Next: Phase 2 — Core Loop
- WhatsApp + Email bidirectional channels
- Task decomposition engine (Epic → sub-tasks → daily actions)
- Stale detection alerts + blocker escalation
- Notes markdown editor + AI expand + backlinks
- Study Library (CRUD, timer, sessions, progress)
- Weekly review + learning digest agents

See `TASK_TRACKER.md` for the complete checkbox list.
