from __future__ import annotations

import logging
import time

import httpx
from django.conf import settings

from apps.ai_assistant.services.gemini_client import GeminiResult

logger = logging.getLogger(__name__)

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"


class OpenRouterError(Exception):
    pass


class OpenRouterTimeoutError(OpenRouterError):
    pass


def generate_response(
    system_prompt: str,
    user_message: str,
    history: list[dict] | None = None,
) -> GeminiResult:
    api_key = getattr(settings, "OPENROUTER_API_KEY", "")
    if not api_key:
        raise OpenRouterError("OPENROUTER_API_KEY is not configured")

    model = getattr(settings, "OPENROUTER_MODEL", "") or "stepfun/step-3.5-flash:free"

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for item in history or []:
        role = "user" if item.get("role") == "user" else "assistant"
        messages.append({"role": role, "content": item.get("content", "")})
    messages.append({"role": "user", "content": user_message})

    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.3,
        "max_tokens": 1024,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    started = time.perf_counter()
    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(OPENROUTER_API_URL, json=payload, headers=headers)
    except httpx.TimeoutException as exc:
        raise OpenRouterTimeoutError(str(exc)) from exc
    except Exception as exc:
        raise OpenRouterError(str(exc)) from exc

    latency_ms = int((time.perf_counter() - started) * 1000)

    if resp.status_code != 200:
        error_detail = resp.text[:500]
        logger.error("OpenRouter API error %s: %s", resp.status_code, error_detail)
        raise OpenRouterError(f"OpenRouter returned {resp.status_code}: {error_detail}")

    data = resp.json()
    choices = data.get("choices", [])
    if not choices:
        raise OpenRouterError("OpenRouter returned no choices")

    choice = choices[0]
    text = choice.get("message", {}).get("content", "").strip()
    finish_reason = choice.get("finish_reason", "")

    usage = data.get("usage", {})
    tokens_in = int(usage.get("prompt_tokens", 0))
    tokens_out = int(usage.get("completion_tokens", 0))

    return GeminiResult(
        text=text,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        latency_ms=latency_ms,
        model_used=model,
        content_filtered=finish_reason in {"content_filter", "safety"},
    )
