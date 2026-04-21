"""
Anchor — Celery Application
"""

import os
from celery import Celery
from celery.schedules import crontab

# Redis URL from environment
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery = Celery(
    "anchor",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=[
        "worker.tasks.llm_tasks",
        "worker.tasks.agent_tasks",
        "worker.tasks.rag_tasks",
    ],
)

celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    # Retry on connection errors
    broker_connection_retry_on_startup=True,
)

# ── Beat Schedule ────────────────────────────────────────────
celery.conf.beat_schedule = {
    # Phase 0: Reset LLM key daily counters at UTC midnight
    "llm-key-health-reset": {
        "task": "worker.tasks.llm_tasks.reset_daily_llm_counters",
        "schedule": crontab(minute=0, hour=0),  # UTC midnight
    },

    # Phase 1: Morning brief — top 3 tasks + energy check
    "morning-brief": {
        "task": "worker.tasks.agent_tasks.morning_brief",
        "schedule": crontab(minute=30, hour=2),  # 8 AM IST (UTC+5:30)
    },

    # Phase 1: Evening shutdown — what moved today?
    "evening-shutdown": {
        "task": "worker.tasks.agent_tasks.evening_shutdown",
        "schedule": crontab(minute=30, hour=13),  # 7 PM IST (UTC+5:30)
    },

    # Phase 1: Stale detection — flag untouched tasks
    "stale-detection": {
        "task": "worker.tasks.agent_tasks.stale_detection",
        "schedule": crontab(minute=0, hour=20, day_of_week="*"),  # 1:30 AM IST
    },

    # Phase 1: Vacation check — auto-end expired vacations + welcome-back
    "vacation-check": {
        "task": "worker.tasks.agent_tasks.vacation_check",
        "schedule": crontab(minute=0, hour=2),  # 7:30 AM IST — check before morning brief
    },

    # Phase 2: Weekly review — Sunday evening digest
    "weekly-review": {
        "task": "worker.tasks.agent_tasks.weekly_review",
        "schedule": crontab(minute=30, hour=12, day_of_week=0),  # Sun 6 PM IST
    },

    # Phase 3: Study neglect scan — daily check for untouched topics
    "study-neglect-scan": {
        "task": "worker.tasks.agent_tasks.study_neglect_scan",
        "schedule": crontab(minute=0, hour=3),  # 8:30 AM IST
    },

    # Phase 3: Auto-index study content to Pinecone — runs nightly
    "study-content-index": {
        "task": "worker.tasks.agent_tasks.study_content_index",
        "schedule": crontab(minute=30, hour=3),  # 9 AM IST
    },

    # Phase 4: Monthly historian — 1st Sunday of each month
    "monthly-historian": {
        "task": "worker.tasks.agent_tasks.monthly_historian",
        "schedule": crontab(minute=0, hour=10, day_of_week=0, day_of_month="1-7"),
    },

    # Phase 5+ stubs:
    # "weekly-status-report": {
    #     "task": "worker.tasks.agent_tasks.weekly_status_report",
    #     "schedule": crontab(minute=0, hour=16, day_of_week=5),
    # },
}

