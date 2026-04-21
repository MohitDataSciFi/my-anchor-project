"""
Anchor — LLM Celery Tasks
"""

from worker.celery_app import celery


@celery.task(name="worker.tasks.llm_tasks.reset_daily_llm_counters")
def reset_daily_llm_counters():
    """
    Reset daily token and error counters for all LLM keys.
    Runs at UTC midnight via Celery Beat.
    Also uncaps any keys that were daily-capped.
    """
    from services.llm_router import get_llm_router

    router = get_llm_router()
    router.reset_daily_counters()
    return {"status": "ok", "message": "Daily LLM counters reset"}
