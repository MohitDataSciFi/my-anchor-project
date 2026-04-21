"""
Anchor — Pydantic Schemas: LLM
"""

from __future__ import annotations

from pydantic import BaseModel


class LLMKeyHealth(BaseModel):
    provider: str
    key_hash: str
    status: str  # active | cooling | dead | capped
    tokens_today: int
    errors_today: int
    last_used_at: str | None = None


class LLMProviderHealth(BaseModel):
    provider: str
    total_keys: int
    active_keys: int
    cooling_keys: int
    dead_keys: int
    capped_keys: int
    total_tokens_today: int
    keys: list[LLMKeyHealth]


class LLMHealthResponse(BaseModel):
    providers: list[LLMProviderHealth]
    total_calls_today: int
    estimated_cost_today_usd: float


class LLMCallLog(BaseModel):
    id: str
    task_type: str
    provider: str
    model: str
    key_hash: str
    tokens_in: int
    tokens_out: int
    latency_ms: int
    success: bool
    error_code: str | None = None
    estimated_cost_usd: float
    created_at: str

    class Config:
        from_attributes = True
