"""
Anchor — Agent Tasks (Celery)
Scheduled tasks for morning brief, evening shutdown, stale detection.
"""

import asyncio
import logging
from datetime import datetime, timezone

from worker.celery_app import celery

logger = logging.getLogger(__name__)


def run_async(coro):
    """Run an async function from a sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery.task(name="worker.tasks.agent_tasks.morning_brief")
def morning_brief():
    """
    Send morning brief to all users at 8 AM.
    - Top 3 tasks for today
    - Any blocked items
    - Energy check prompt
    """
    run_async(_morning_brief())


async def _morning_brief():
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from services.task_service import get_today_tasks, get_task_stats
    from services.focus_service import should_send
    from services.notification_service import send_telegram

    async with async_session_factory() as db:
        result = await db.execute(select(User).where(User.telegram_chat_id.isnot(None)))
        users = list(result.scalars().all())

        for user in users:
            if not await should_send(user.id, db):
                continue

            tasks = await get_today_tasks(user.id, db, limit=3)
            stats = await get_task_stats(user.id, db)

            if not tasks:
                msg = "🌅 *Good morning!* No active tasks. Enjoy a clear day or capture something new!"
            else:
                lines = [f"🌅 *Good morning!* Here's your focus for today:\n"]
                for i, t in enumerate(tasks, 1):
                    status_icon = {"doing": "🔵", "blocked": "🔴", "todo": "⚪"}.get(t.status, "⚪")
                    lines.append(f"{i}. {status_icon} {t.title}")
                lines.append(f"\n📊 Active: {stats['active']} | Stale: {stats['stale']} | Closure: {stats['closure_rate']}%")
                if stats['stale'] > 0:
                    lines.append(f"⚠️ You have {stats['stale']} stale items that need attention.")
                msg = "\n".join(lines)

            await send_telegram(user.telegram_chat_id, msg)
            logger.info(f"Morning brief sent to user {user.id}")


@celery.task(name="worker.tasks.agent_tasks.evening_shutdown")
def evening_shutdown():
    """
    Send evening shutdown prompt at 7 PM.
    - What moved today?
    - Auto-mark stale items
    """
    run_async(_evening_shutdown())


async def _evening_shutdown():
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from services.task_service import get_today_tasks
    from services.focus_service import should_send
    from services.notification_service import send_telegram

    async with async_session_factory() as db:
        result = await db.execute(select(User).where(User.telegram_chat_id.isnot(None)))
        users = list(result.scalars().all())

        for user in users:
            if not await should_send(user.id, db):
                continue

            tasks = await get_today_tasks(user.id, db, limit=5)
            doing = [t for t in tasks if t.status == "doing"]

            msg = "🌙 *End of day check-in:*\n\n"
            if doing:
                msg += "Still in progress:\n"
                for t in doing:
                    msg += f"  • {t.title}\n"
                msg += "\nAnything you can close out before tomorrow?"
            else:
                msg += "No tasks in progress. Did anything move today?"

            await send_telegram(user.telegram_chat_id, msg)
            logger.info(f"Evening shutdown sent to user {user.id}")


@celery.task(name="worker.tasks.agent_tasks.stale_detection")
def stale_detection():
    """Run nightly stale task detection at 2 AM."""
    run_async(_stale_detection())


async def _stale_detection():
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from models.task import Task
    from models.enums import TaskStatus
    from services.task_service import get_stale_tasks
    from services.notification_service import send_telegram
    from services.focus_service import should_send

    async with async_session_factory() as db:
        result = await db.execute(select(User))
        users = list(result.scalars().all())

        for user in users:
            if not await should_send(user.id, db):
                continue

            # 1. Flag stale tasks (untouched > 5 days)
            stale = await get_stale_tasks(user.id, db, stale_days=5)
            if stale:
                for task in stale:
                    if task.stale_at is None:
                        task.stale_at = datetime.now(timezone.utc)

                # Send stale alert
                if user.telegram_chat_id:
                    stale_names = "\n".join(f"  • {t.title[:50]}" for t in stale[:5])
                    msg = (
                        f"⚠️ *{len(stale)} stale tasks* (untouched >5 days):\n"
                        f"{stale_names}\n\n"
                        "Consider: park, kill, or re-prioritize them."
                    )
                    await send_telegram(user.telegram_chat_id, msg)

            # 2. Blocker escalation (blocked > 3 days)
            three_days_ago = datetime.now(timezone.utc) - timedelta(days=3)
            blocked_result = await db.execute(
                select(Task).where(
                    Task.user_id == user.id,
                    Task.status == TaskStatus.BLOCKED.value,
                    Task.last_touched_at < three_days_ago,
                )
            )
            old_blocked = list(blocked_result.scalars().all())

            if old_blocked and user.telegram_chat_id:
                for task in old_blocked[:3]:
                    msg = (
                        f"🚨 *Blocker escalation:* \"{task.title[:50]}\"\n"
                        f"Blocked for >3 days.\n"
                    )
                    # Check if description mentions waiting on someone
                    desc = (task.description or "").lower()
                    if "waiting on" in desc or "waiting for" in desc:
                        msg += (
                            f"\n💬 *Suggested follow-up:*\n"
                            f"\"Hi — just checking in on the blocker for "
                            f"'{task.title[:40]}'. Any update?\""
                        )
                    msg += "\nAction: unblock, re-assign, or escalate."
                    await send_telegram(user.telegram_chat_id, msg)

            await db.commit()
            total = len(stale) + len(old_blocked)
            if total:
                logger.info(
                    f"Stale detection: {len(stale)} stale, "
                    f"{len(old_blocked)} blocked >3d for user {user.id}"
                )


@celery.task(name="worker.tasks.agent_tasks.vacation_check")
def vacation_check():
    """Check for expired vacations and send welcome-back summary."""
    run_async(_vacation_check())


async def _vacation_check():
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from models.focus import UserVacation
    from services.task_service import get_task_stats, get_stale_tasks, get_today_tasks
    from services.notification_service import send_telegram

    today = datetime.now(timezone.utc).date()

    async with async_session_factory() as db:
        # Find active vacations that have ended
        result = await db.execute(
            select(UserVacation).where(
                UserVacation.active == True,
                UserVacation.end_date.isnot(None),
                UserVacation.end_date < today,
            )
        )
        expired_vacations = list(result.scalars().all())

        for vac in expired_vacations:
            user_id = vac.user_id

            # End the vacation
            vac.active = False
            await db.flush()

            # Get user for telegram
            user_result = await db.execute(
                select(User).where(User.id == user_id)
            )
            user = user_result.scalar_one_or_none()
            if not user or not user.telegram_chat_id:
                continue

            # Build welcome-back summary
            stats = await get_task_stats(user_id, db)
            stale = await get_stale_tasks(user_id, db)
            top_tasks = await get_today_tasks(user_id, db, limit=3)

            msg = "🏖️ *Welcome back!* Here's what's waiting:\n\n"
            msg += f"📊 *Dashboard:*\n"
            msg += f"  Active tasks: {stats['active']}\n"
            msg += f"  In progress: {stats['doing']}\n"
            msg += f"  Blocked: {stats['blocked']}\n"
            msg += f"  Stale items: {stats['stale']}\n"
            msg += f"  Closure rate: {stats['closure_rate']}%\n"

            if stale:
                msg += f"\n⚠️ *{len(stale)} stale tasks* need attention:\n"
                for t in stale[:5]:
                    msg += f"  • {t.title[:50]}\n"

            if top_tasks:
                msg += f"\n🎯 *Suggested focus for today:*\n"
                for i, t in enumerate(top_tasks, 1):
                    msg += f"  {i}. {t.title[:50]}\n"

            msg += "\nTake it easy — ease back in with one task at a time. 💪"

            await send_telegram(user.telegram_chat_id, msg)
            await db.commit()
            logger.info(f"Welcome-back summary sent to user {user_id}")


@celery.task(name="worker.tasks.agent_tasks.weekly_review")
def weekly_review():
    """Generate and send weekly digest every Sunday evening."""
    run_async(_weekly_review())


async def _weekly_review():
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from services.digest_service import generate_weekly_digest
    from services.notification_service import send_telegram
    from services.focus_service import should_send

    async with async_session_factory() as db:
        result = await db.execute(select(User))
        users = list(result.scalars().all())

        for user in users:
            if not await should_send(user.id, db):
                continue
            if not user.telegram_chat_id:
                continue

            try:
                digest = await generate_weekly_digest(user.id, db)
                msg = f"📊 *Your Weekly Review*\n\n{digest}"
                await send_telegram(user.telegram_chat_id, msg)
                logger.info(f"Weekly digest sent to user {user.id}")
            except Exception as e:
                logger.error(f"Weekly digest failed for user {user.id}: {e}")


@celery.task(name="worker.tasks.agent_tasks.study_neglect_scan")
def study_neglect_scan():
    """Scan for neglected study topics (14+ days) and send reminders."""
    run_async(_study_neglect_scan())


async def _study_neglect_scan():
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from models.study import StudyTopic
    from models.enums import StudyTopicStatus
    from services.notification_service import send_telegram

    async with async_session_factory() as db:
        result = await db.execute(select(User))
        users = list(result.scalars().all())

        fourteen_days_ago = datetime.now(timezone.utc) - timedelta(days=14)

        for user in users:
            if not user.telegram_chat_id:
                continue

            # Find neglected topics
            neglected_result = await db.execute(
                select(StudyTopic).where(
                    StudyTopic.user_id == user.id,
                    StudyTopic.status.in_([
                        StudyTopicStatus.IN_PROGRESS.value,
                        StudyTopicStatus.NOT_STARTED.value,
                    ]),
                    StudyTopic.last_studied_at < fourteen_days_ago,
                    StudyTopic.parent_topic_id.is_(None),  # Root topics only
                )
            )
            neglected = list(neglected_result.scalars().all())

            if neglected:
                # Flag needs_review
                for topic in neglected:
                    topic.needs_review = True

                # Send reminder
                topic_list = "\n".join(f"  • {t.icon or '📚'} {t.title}" for t in neglected[:5])
                msg = (
                    f"📚 *Study check-in:* {len(neglected)} topic(s) need attention\n"
                    f"(untouched 14+ days)\n\n{topic_list}\n\n"
                    "Even 15 minutes helps maintain momentum! 💪"
                )
                await send_telegram(user.telegram_chat_id, msg)

            await db.commit()
            if neglected:
                logger.info(f"Study neglect: {len(neglected)} topics flagged for user {user.id}")


@celery.task(name="worker.tasks.agent_tasks.study_content_index")
def study_content_index():
    """Auto-index study content blocks to Pinecone for RAG search."""
    run_async(_study_content_index())


async def _study_content_index():
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.study import StudyContent, StudyTopic
    from services.rag_service import index_document

    async with async_session_factory() as db:
        # Get all content blocks that haven't been indexed yet
        # (we check by looking for content with text)
        result = await db.execute(
            select(StudyContent, StudyTopic.user_id, StudyTopic.title)
            .join(StudyTopic, StudyContent.topic_id == StudyTopic.id)
            .where(StudyContent.content_md.isnot(None))
            .limit(50)
        )
        rows = result.all()

        indexed = 0
        for content, user_id, topic_title in rows:
            try:
                text = f"[Study: {topic_title}] {content.title or ''}\n{content.content_md}"
                await index_document(
                    doc_id=content.id,
                    text=text[:2000],
                    user_id=user_id,
                    doc_type="study_content",
                    metadata={"topic_title": topic_title, "block_type": content.block_type},
                )
                indexed += 1
            except Exception as e:
                logger.warning(f"Study content index failed for {content.id}: {e}")

        if indexed:
            logger.info(f"Indexed {indexed} study content blocks to Pinecone")


@celery.task(name="worker.tasks.agent_tasks.monthly_historian")
def monthly_historian():
    """Generate monthly retrospective for all users."""
    run_async(_monthly_historian())


async def _monthly_historian():
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from models.career import StatusReport
    from services.career_service import generate_monthly_review
    from services.notification_service import send_telegram

    async with async_session_factory() as db:
        result = await db.execute(select(User))
        users = list(result.scalars().all())

        for user in users:
            try:
                review = await generate_monthly_review(user.id, db)
                now = datetime.now(timezone.utc)

                # Store as StatusReport
                report = StatusReport(
                    user_id=user.id,
                    period_start=(now - timedelta(days=30)).date(),
                    period_end=now.date(),
                    kind="monthly",
                    draft_md=review,
                )
                db.add(report)
                await db.commit()

                # Notify via Telegram
                if user.telegram_chat_id:
                    await send_telegram(
                        user.telegram_chat_id,
                        f"📊 *Monthly Review Ready!*\n\n"
                        f"Your retrospective for the past month has been generated.\n"
                        f"Check it out in Anchor → Career → Monthly Review."
                    )
                logger.info(f"Monthly review generated for user {user.id}")
            except Exception as e:
                logger.error(f"Monthly historian failed for user {user.id}: {e}")

