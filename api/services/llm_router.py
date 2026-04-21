"""
Anchor — LLM Provider Clients & Router Class
Part 2: Provider implementations and the main LLMRouter orchestrator.
"""

from __future__ import annotations

import json
import logging
import time
from typing import AsyncGenerator, Optional

import httpx

from core.config import get_settings
from core.security import hash_api_key
from services.llm_router import (
    ROUTING, FALLBACK_ORDER, PROVIDER_URLS, DEFAULT_MODELS,
    KeyPool, KeyState, LLMResponse, ProviderError,
)

logger = logging.getLogger(__name__)
settings = get_settings()


class OpenAICompatibleProvider:
    """Works for Groq, DeepSeek, and OpenAI (all use OpenAI-compatible API)."""

    def __init__(self, provider: str):
        self.provider = provider
        self.base_url = PROVIDER_URLS.get(provider, "")
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=120.0)
        return self._client

    async def chat(self, key: str, model: str, messages: list[dict], **kw) -> LLMResponse:
        client = await self._get_client()
        start = time.time()
        resp = await client.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages,
                  "temperature": kw.get("temperature", 0.7),
                  "max_tokens": kw.get("max_tokens", 4096)},
        )
        latency = int((time.time() - start) * 1000)
        if resp.status_code != 200:
            raise ProviderError(self.provider, resp.status_code, resp.text)
        data = resp.json()
        usage = data.get("usage", {})
        return LLMResponse(
            content=data["choices"][0]["message"]["content"],
            model=model, provider=self.provider, key_hash=hash_api_key(key),
            tokens_in=usage.get("prompt_tokens", 0),
            tokens_out=usage.get("completion_tokens", 0),
            latency_ms=latency, raw_response=data,
        )

    async def chat_stream(self, key: str, model: str, messages: list[dict], **kw) -> AsyncGenerator[str, None]:
        client = await self._get_client()
        async with client.stream(
            "POST", f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "stream": True,
                  "temperature": kw.get("temperature", 0.7),
                  "max_tokens": kw.get("max_tokens", 4096)},
        ) as resp:
            if resp.status_code != 200:
                body = await resp.aread()
                raise ProviderError(self.provider, resp.status_code, body.decode())
            async for line in resp.aiter_lines():
                if line.startswith("data: ") and line[6:] != "[DONE]":
                    try:
                        c = json.loads(line[6:])["choices"][0].get("delta", {}).get("content", "")
                        if c:
                            yield c
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()


class GeminiProvider:
    """Google Gemini API client."""

    def __init__(self):
        self.provider = "gemini"
        self.base_url = PROVIDER_URLS["gemini"]
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=120.0)
        return self._client

    def _convert_messages(self, messages: list[dict]) -> tuple[list[dict], Optional[str]]:
        gemini_msgs, sys = [], None
        for m in messages:
            if m["role"] == "system":
                sys = m["content"]
            else:
                gemini_msgs.append({"role": "user" if m["role"] == "user" else "model",
                                    "parts": [{"text": m["content"]}]})
        return gemini_msgs, sys

    async def chat(self, key: str, model: str, messages: list[dict], **kw) -> LLMResponse:
        client = await self._get_client()
        start = time.time()
        g_msgs, sys = self._convert_messages(messages)
        body: dict = {"contents": g_msgs,
                      "generationConfig": {"temperature": kw.get("temperature", 0.7),
                                           "maxOutputTokens": kw.get("max_tokens", 4096)}}
        if sys:
            body["systemInstruction"] = {"parts": [{"text": sys}]}
        resp = await client.post(
            f"{self.base_url}/models/{model}:generateContent?key={key}",
            headers={"Content-Type": "application/json"}, json=body,
        )
        latency = int((time.time() - start) * 1000)
        if resp.status_code != 200:
            raise ProviderError(self.provider, resp.status_code, resp.text)
        data = resp.json()
        usage = data.get("usageMetadata", {})
        return LLMResponse(
            content=data["candidates"][0]["content"]["parts"][0]["text"],
            model=model, provider=self.provider, key_hash=hash_api_key(key),
            tokens_in=usage.get("promptTokenCount", 0),
            tokens_out=usage.get("candidatesTokenCount", 0),
            latency_ms=latency, raw_response=data,
        )

    async def chat_stream(self, key: str, model: str, messages: list[dict], **kw) -> AsyncGenerator[str, None]:
        client = await self._get_client()
        g_msgs, sys = self._convert_messages(messages)
        body: dict = {"contents": g_msgs,
                      "generationConfig": {"temperature": kw.get("temperature", 0.7),
                                           "maxOutputTokens": kw.get("max_tokens", 4096)}}
        if sys:
            body["systemInstruction"] = {"parts": [{"text": sys}]}
        async with client.stream(
            "POST", f"{self.base_url}/models/{model}:streamGenerateContent?alt=sse&key={key}",
            headers={"Content-Type": "application/json"}, json=body,
        ) as resp:
            if resp.status_code != 200:
                b = await resp.aread()
                raise ProviderError(self.provider, resp.status_code, b.decode())
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    try:
                        parts = json.loads(line[6:]).get("candidates", [{}])[0] \
                            .get("content", {}).get("parts", [])
                        for p in parts:
                            if t := p.get("text", ""):
                                yield t
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue

    async def embed(self, key: str, text: str, model: str = "text-embedding-004") -> list[float]:
        client = await self._get_client()
        resp = await client.post(
            f"{self.base_url}/models/{model}:embedContent?key={key}",
            headers={"Content-Type": "application/json"},
            json={"model": f"models/{model}", "content": {"parts": [{"text": text}]}},
        )
        if resp.status_code != 200:
            raise ProviderError(self.provider, resp.status_code, resp.text)
        return resp.json()["embedding"]["values"]

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()


class LLMRouter:
    """Central LLM abstraction with multi-key rotation and provider fallback."""

    def __init__(self):
        self._pools: dict[str, KeyPool] = {}
        self._providers: dict[str, OpenAICompatibleProvider | GeminiProvider] = {}
        self._initialized = False

    def initialize(self):
        if self._initialized:
            return
        for prov in ("groq", "deepseek", "openai", "anthropic"):
            keys = settings.get_keys(prov)
            if keys:
                self._pools[prov] = KeyPool(prov, keys, settings.get_daily_cap(prov))
                self._providers[prov] = OpenAICompatibleProvider(prov)
        gemini_keys = settings.get_keys("gemini")
        if gemini_keys:
            self._pools["gemini"] = KeyPool("gemini", gemini_keys, settings.get_daily_cap("gemini"))
            self._providers["gemini"] = GeminiProvider()
        self._initialized = True
        logger.info(f"LLM Router ready — providers: {list(self._pools.keys())}")

    def _fallback_chain(self, primary: str) -> list[str]:
        return [primary] + [p for p in FALLBACK_ORDER if p != primary and p in self._pools]

    async def chat(self, task_type: str, messages: list[dict],
                   user_id: Optional[str] = None, **kw) -> LLMResponse:
        self.initialize()
        if task_type not in ROUTING:
            raise ValueError(f"Unknown task_type: {task_type}")
        primary, model = ROUTING[task_type]
        last_err = None
        for prov in self._fallback_chain(primary):
            pool = self._pools[prov]
            cur_model = model if prov == primary else DEFAULT_MODELS.get(prov, model)
            ks = pool.get_next()
            if not ks:
                continue
            try:
                resp = await self._providers[prov].chat(ks.key, cur_model, messages, **kw)
                pool.report_success(ks.key_hash, resp.tokens_in + resp.tokens_out)
                return resp
            except ProviderError as e:
                pool.report_error(ks.key_hash, e.status_code)
                last_err = e
            except Exception as e:
                last_err = e
        raise RuntimeError(f"All providers failed for {task_type}: {last_err}")

    async def chat_stream(self, task_type: str, messages: list[dict],
                          user_id: Optional[str] = None, **kw) -> AsyncGenerator[str, None]:
        self.initialize()
        if task_type not in ROUTING:
            raise ValueError(f"Unknown task_type: {task_type}")
        primary, model = ROUTING[task_type]
        for prov in self._fallback_chain(primary):
            pool = self._pools[prov]
            cur_model = model if prov == primary else DEFAULT_MODELS.get(prov, model)
            ks = pool.get_next()
            if not ks:
                continue
            try:
                async for chunk in self._providers[prov].chat_stream(ks.key, cur_model, messages, **kw):
                    yield chunk
                pool.report_success(ks.key_hash, 0)
                return
            except ProviderError as e:
                pool.report_error(ks.key_hash, e.status_code)
        raise RuntimeError(f"All providers failed for streaming {task_type}")

    async def embed(self, text: str, user_id: Optional[str] = None) -> list[float]:
        self.initialize()
        pool = self._pools.get("gemini")
        if not pool:
            raise RuntimeError("No Gemini keys for embeddings")
        ks = pool.get_next()
        if not ks:
            raise RuntimeError("All Gemini keys exhausted")
        prov = self._providers["gemini"]
        assert isinstance(prov, GeminiProvider)
        try:
            result = await prov.embed(ks.key, text)
            pool.report_success(ks.key_hash, len(text) // 4)
            return result
        except ProviderError as e:
            pool.report_error(ks.key_hash, e.status_code)
            raise

    def get_health(self) -> dict:
        self.initialize()
        return {p: {"stats": pool.stats, "keys": pool.health()} for p, pool in self._pools.items()}

    def reset_daily_counters(self):
        for pool in self._pools.values():
            pool.reset_daily()

    async def close(self):
        for p in self._providers.values():
            await p.close()


_router: Optional[LLMRouter] = None

def get_llm_router() -> LLMRouter:
    global _router
    if _router is None:
        _router = LLMRouter()
        _router.initialize()
    return _router

llm = get_llm_router
