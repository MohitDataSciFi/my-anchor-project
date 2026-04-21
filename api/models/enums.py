"""
Anchor — Enumeration Types
All enums used across the data model.
"""

import enum


class TaskStatus(str, enum.Enum):
    TODO = "todo"
    DOING = "doing"
    WAITING_ON = "waiting_on"
    RESEARCHING = "researching"
    BLOCKED = "blocked"
    PARKED = "parked"
    DONE = "done"
    KILLED = "killed"


class EnergyLevel(str, enum.Enum):
    DEEP = "deep"
    MEDIUM = "medium"
    LIGHT = "light"


class StudyTopicStatus(str, enum.Enum):
    NOT_STARTED = "not_started"
    LEARNING = "learning"
    PRACTICING = "practicing"
    CONFIDENT = "confident"
    MASTERED = "mastered"


class StudySessionMode(str, enum.Enum):
    READING = "reading"
    WATCHING = "watching"
    PRACTICING = "practicing"
    REVIEWING = "reviewing"
    PROJECT = "project"


class StudyContentBlockType(str, enum.Enum):
    CONCEPT = "concept"
    CODE = "code"
    GOTCHA = "gotcha"
    QUESTION = "question"
    RESOURCE = "resource"


class ReadingStatus(str, enum.Enum):
    QUEUED = "queued"
    READING = "reading"
    DONE = "done"
    SKIMMED = "skimmed"
    ABANDONED = "abandoned"


class ReadingSourceType(str, enum.Enum):
    PAPER = "paper"
    ARTICLE = "article"
    BLOG = "blog"
    BOOK = "book"
    VIDEO = "video"
    DOC = "doc"


class FocusMode(str, enum.Enum):
    POMODORO = "pomodoro"
    DEEP_WORK = "deep_work"
    STUDY = "study"


class CaptureType(str, enum.Enum):
    TASK = "task"
    IDEA = "idea"
    QUESTION = "question"
    BUG = "bug"
    LEARNING = "learning"
    BLOCKER = "blocker"
    REFERENCE = "reference"


class ChannelType(str, enum.Enum):
    WEB = "web"
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    EMAIL = "email"
    SLACK = "slack"


class IntegrationProvider(str, enum.Enum):
    GITHUB = "github"
    JIRA = "jira"
    NOTION = "notion"
    GOOGLE = "google"
    SLACK = "slack"
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"


class IntegrationStatus(str, enum.Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"


class LLMKeyStatus(str, enum.Enum):
    ACTIVE = "active"
    COOLING = "cooling"
    DEAD = "dead"
    CAPPED = "capped"


class StatusReportKind(str, enum.Enum):
    WEEKLY = "weekly"
    QUARTERLY = "quarterly"
    CUSTOM = "custom"


class MeetingSource(str, enum.Enum):
    GOOGLE_CALENDAR = "google_calendar"
    MANUAL = "manual"


class ProjectStatus(str, enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class NudgeStatus(str, enum.Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    SKIPPED = "skipped"
