"""
Anchor — FastAPI Application Entry Point
"""

from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from core.config import get_settings
from core.database import init_db

settings = get_settings()

# ── Structured Logging ───────────────────────────────────────
logging.basicConfig(
    level=logging.INFO if settings.is_dev else logging.WARNING,
    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
)
logger = logging.getLogger("anchor")


# ── Lifespan ─────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info(f"🔱 Anchor starting in {settings.ENVIRONMENT} mode")

    # Init DB tables (dev only — use Alembic in production)
    if settings.is_dev:
        # Import all models so they're registered
        import models  # noqa: F401
        await init_db()
        logger.info("Database tables created (dev mode)")

    # Init LLM router
    from services.llm_router import get_llm_router
    router = get_llm_router()
    health = router.get_health()
    for provider, data in health.items():
        s = data["stats"]
        logger.info(f"  LLM {provider}: {s['active']}/{s['total']} keys active")

    yield

    # Shutdown
    router = get_llm_router()
    await router.close()
    logger.info("🔱 Anchor shut down")


# ── App ──────────────────────────────────────────────────────
app = FastAPI(
    title="Anchor API",
    description="Personal Work OS for Data People",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ─────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        settings.APP_URL,
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request ID Middleware ────────────────────────────────────
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    request.state.request_id = request_id
    response: Response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


# ── Routers ──────────────────────────────────────────────────
from routers.auth import router as auth_router
from routers.health import router as health_router
from routers.llm_settings import router as llm_settings_router
from routers.captures import router as captures_router
from routers.tasks import router as tasks_router
from routers.clarifier import router as clarifier_router
from routers.standups import router as standups_router
from routers.focus import router as focus_router
from routers.notes import router as notes_router
from routers.telegram_webhook import router as telegram_router
from routers.whatsapp_webhook import router as whatsapp_router
from routers.email_webhook import router as email_router
from routers.study import router as study_router
from routers.integrations import router as integrations_router
from routers.meetings import router as meetings_router
from routers.reading import router as reading_router
from routers.analytics import router as analytics_router
from routers.flashcards import router as flashcards_router
from routers.career import router as career_router

app.include_router(auth_router)
app.include_router(health_router)
app.include_router(llm_settings_router)
app.include_router(captures_router)
app.include_router(tasks_router)
app.include_router(clarifier_router)
app.include_router(standups_router)
app.include_router(focus_router)
app.include_router(notes_router)
app.include_router(telegram_router)
app.include_router(whatsapp_router)
app.include_router(email_router)
app.include_router(study_router)
app.include_router(integrations_router)
app.include_router(meetings_router)
app.include_router(reading_router)
app.include_router(analytics_router)
app.include_router(flashcards_router)
app.include_router(career_router)


# ── Root ─────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {
        "app": "Anchor",
        "version": "0.1.0",
        "docs": "/docs",
    }
