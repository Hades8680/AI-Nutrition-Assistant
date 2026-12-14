"""Minimal JSON-only LLM call for safety checks.

Returns an explicit error code instead of None so callers can tell the user WHY
a check did not run. Uses only the keys in `settings` (no .env scraping): if
nothing is configured the answer is NOT_CONFIGURED, not a silent guess.
"""
import json
import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


@dataclass(frozen=True)
class LlmResult:
    data: Optional[Dict[str, Any]] = None
    # NOT_CONFIGURED | TIMEOUT | HTTP_ERROR | INVALID_JSON
    error: Optional[str] = None


def _parse_object(text: str) -> Optional[Dict[str, Any]]:
    text = (text or "").strip()
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


async def generate_json(system: str, prompt: str, timeout: float = 20.0) -> LlmResult:
    gemini_key = (settings.GEMINI_API_KEY or "").strip()
    openai_key = (settings.OPENAI_API_KEY or "").strip()
    if not gemini_key and not openai_key:
        return LlmResult(error="NOT_CONFIGURED")

    last_error = "HTTP_ERROR"
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            if gemini_key:
                res = await client.post(
                    GEMINI_URL.format(model=settings.GEMINI_MODEL),
                    headers={"x-goog-api-key": gemini_key},  # header, not ?key=, so it never lands in a URL log
                    json={
                        "systemInstruction": {"parts": [{"text": system}]},
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
                    },
                )
                if res.status_code == 200:
                    try:
                        text = res.json()["candidates"][0]["content"]["parts"][0]["text"]
                    except (KeyError, IndexError, ValueError):
                        text = ""
                    data = _parse_object(text)
                    if data is not None:
                        return LlmResult(data=data)
                    last_error = "INVALID_JSON"
                else:
                    logger.warning("Gemini safety call returned HTTP %s", res.status_code)
            if openai_key:
                res = await client.post(
                    f"{settings.OPENAI_BASE_URL}/chat/completions",
                    headers={"Authorization": f"Bearer {openai_key}"},
                    json={
                        "model": settings.AI_MODEL,
                        "messages": [{"role": "system", "content": system},
                                     {"role": "user", "content": prompt}],
                        "response_format": {"type": "json_object"},
                        "temperature": 0,
                    },
                )
                if res.status_code == 200:
                    try:
                        text = res.json()["choices"][0]["message"]["content"]
                    except (KeyError, IndexError, ValueError):
                        text = ""
                    data = _parse_object(text)
                    if data is not None:
                        return LlmResult(data=data)
                    last_error = "INVALID_JSON"
                else:
                    logger.warning("OpenAI-compatible safety call returned HTTP %s", res.status_code)
    except httpx.TimeoutException:
        return LlmResult(error="TIMEOUT")
    except httpx.HTTPError as e:
        logger.warning("LLM safety call failed: %s", type(e).__name__)
        return LlmResult(error="HTTP_ERROR")
    return LlmResult(error=last_error)
