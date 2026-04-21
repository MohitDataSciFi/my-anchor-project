"""
Anchor — Seed Script
Creates a demo user with example tasks, notes, and study topics.
Run: python scripts/seed.py
"""

import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone, timedelta

# Add the api directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from core.database import Base
import models  # noqa: F401 — register all models
from models.user import User
from models.project import Project
from models.task import Task
from models.note import Note
from models.study import StudyTopic, StudyContent


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://anchor:anchor@localhost:5432/anchor",
)


async def seed():
    engine = create_async_engine(DATABASE_URL)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as db:
        # ── Demo User ────────────────────────────────────
        user = User(
            id=str(uuid.uuid4()),
            email="demo@anchor.dev",
            name="Demo User",
            timezone="Asia/Kolkata",
            wip_limit=5,
        )
        db.add(user)
        await db.flush()
        print(f"✅ Created user: {user.email} (id: {user.id})")

        # ── Projects ─────────────────────────────────────
        proj_etl = Project(user_id=user.id, name="Glue ETL Pipeline", description="AWS Glue pipeline for data lake ingestion")
        proj_ml = Project(user_id=user.id, name="ML Model Serving", description="Deploy ML model to production with FastAPI")
        db.add_all([proj_etl, proj_ml])
        await db.flush()

        # ── Tasks (5 with different statuses) ────────────
        now = datetime.now(timezone.utc)
        tasks_data = [
            {"title": "Fix Spark partition skew in daily job",
             "outcome": "Daily job completes in <30 min with no executor OOM errors",
             "status": "doing", "priority": 3, "energy_required": "deep",
             "project_id": proj_etl.id, "tags": ["spark", "performance"]},
            {"title": "Write unit tests for transform layer",
             "outcome": "90%+ coverage on transform functions, all tests passing in CI",
             "status": "todo", "priority": 2, "energy_required": "medium",
             "project_id": proj_etl.id, "tags": ["testing", "spark"]},
            {"title": "Deploy FastAPI model endpoint to staging",
             "outcome": "Model endpoint responds at /predict with <200ms p95 latency on staging",
             "status": "blocked", "priority": 3, "energy_required": "deep",
             "project_id": proj_ml.id, "tags": ["deployment", "fastapi"]},
            {"title": "Read paper: Attention Is All You Need",
             "outcome": "Written summary with key insights, 3 flashcards created",
             "status": "todo", "priority": 1, "energy_required": "medium",
             "tags": ["reading", "ml", "transformers"]},
            {"title": "Set up monitoring dashboard for ETL",
             "outcome": "Grafana dashboard with job duration, row counts, and error rate panels",
             "status": "parked", "priority": 1, "energy_required": "light",
             "project_id": proj_etl.id, "tags": ["monitoring", "grafana"],
             "closed_reason": "parked"},
        ]
        for td in tasks_data:
            task = Task(user_id=user.id, **td)
            db.add(task)
        await db.flush()
        print(f"✅ Created 5 tasks")

        # ── Notes (3) ────────────────────────────────────
        notes_data = [
            {"title": "Spark Partition Skew — Root Cause Analysis",
             "content_md": "## Problem\nDaily job OOM at executor level.\n\n## Root Cause\nSalted join on `customer_id` has 10x skew on top 100 customers.\n\n## Fix\n- Broadcast the small dimension table\n- AQE + `spark.sql.adaptive.skewJoin.enabled=true`\n- Custom salting for the hot keys",
             "project_id": proj_etl.id, "tags": ["spark", "debugging"]},
            {"title": "FastAPI Deployment Checklist",
             "content_md": "- [ ] Dockerfile with multi-stage build\n- [ ] Health check endpoint\n- [ ] Load test with locust\n- [ ] Set up CI/CD pipeline\n- [ ] Configure auto-scaling",
             "project_id": proj_ml.id, "tags": ["deployment", "checklist"]},
            {"title": "Transformer Architecture Notes",
             "content_md": "## Key Concepts\n- Self-attention mechanism\n- Multi-head attention\n- Positional encoding (sinusoidal)\n- Layer normalization\n\n## Questions\n- Why layer norm instead of batch norm?\n- How does the attention mask work for decoder?",
             "tags": ["ml", "transformers", "learning"]},
        ]
        for nd in notes_data:
            note = Note(user_id=user.id, **nd)
            db.add(note)
        await db.flush()
        print(f"✅ Created 3 notes")

        # ── Study Topics ─────────────────────────────────
        # Topic 1: Apache Spark
        spark = StudyTopic(
            user_id=user.id, title="Apache Spark",
            description="Distributed computing framework for big data",
            icon="⚡", color="#E25A1C",
            status="learning", confidence=3,
            target_hours_per_week=3.0,
            last_studied_at=now - timedelta(days=2),
        )
        db.add(spark)
        await db.flush()

        # Sub-topics for Spark
        part = StudyTopic(
            user_id=user.id, parent_topic_id=spark.id,
            title="Partitioning", icon="📦", color="#E25A1C",
            status="practicing", confidence=4,
        )
        joins = StudyTopic(
            user_id=user.id, parent_topic_id=spark.id,
            title="Joins & Shuffles", icon="🔗", color="#E25A1C",
            status="learning", confidence=2,
        )
        db.add_all([part, joins])
        await db.flush()

        # Content blocks for Partitioning
        db.add_all([
            StudyContent(topic_id=part.id, block_type="concept", title="Hash vs Range Partitioning",
                         content_md="**Hash partitioning**: `hash(key) % numPartitions` — good for uniform distribution.\n**Range partitioning**: sorted ranges — good for range queries.",
                         position=0),
            StudyContent(topic_id=part.id, block_type="code", title="Repartition Example",
                         content_md="```python\ndf = df.repartition(200, 'customer_id')\n# vs\ndf = df.coalesce(50)  # reduce without shuffle\n```",
                         position=1),
            StudyContent(topic_id=part.id, block_type="gotcha", title="coalesce vs repartition",
                         content_md="⚠️ `coalesce` can create uneven partitions if source has skew. Always check partition sizes with `df.rdd.glom().map(len).collect()`.",
                         position=2),
        ])

        # Topic 2: System Design
        sysdes = StudyTopic(
            user_id=user.id, title="System Design",
            description="Distributed system design patterns and architecture",
            icon="🏗️", color="#4A90D9",
            status="learning", confidence=2,
            target_hours_per_week=2.0,
        )
        db.add(sysdes)
        await db.flush()

        lb = StudyTopic(
            user_id=user.id, parent_topic_id=sysdes.id,
            title="Load Balancers", icon="⚖️", color="#4A90D9",
            status="not_started", confidence=1,
        )
        caching = StudyTopic(
            user_id=user.id, parent_topic_id=sysdes.id,
            title="Caching Strategies", icon="💾", color="#4A90D9",
            status="learning", confidence=3,
        )
        db.add_all([lb, caching])
        await db.flush()

        db.add_all([
            StudyContent(topic_id=caching.id, block_type="concept", title="Cache-Aside Pattern",
                         content_md="App checks cache first → miss → load from DB → write to cache.\nPros: Simple, lazy population.\nCons: Cache miss = 2 calls.",
                         position=0),
            StudyContent(topic_id=caching.id, block_type="concept", title="Write-Through vs Write-Behind",
                         content_md="**Write-through**: write to cache + DB simultaneously (consistent but slower).\n**Write-behind**: write to cache, async write to DB (fast but risk of data loss).",
                         position=1),
        ])

        await db.commit()
        print(f"✅ Created 2 study topics with sub-topics and content")
        print(f"\n🔱 Seed complete! Login with: demo@anchor.dev")


if __name__ == "__main__":
    asyncio.run(seed())
