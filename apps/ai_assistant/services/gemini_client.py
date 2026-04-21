from __future__ import annotations

from dataclasses import dataclass
import time

from google import genai
from google.genai import types
from django.conf import settings


class GeminiError(Exception):
    pass


class GeminiTimeoutError(GeminiError):
    pass


@dataclass(slots=True)
class GeminiResult:
    text: str
    tokens_in: int
    tokens_out: int
    latency_ms: int
    model_used: str
    content_filtered: bool = False


def generate_response(system_prompt: str, user_message: str, history: list[dict] | None = None) -> GeminiResult:
    if not settings.GEMINI_API_KEY:
        raise GeminiError("GEMINI_API_KEY is not configured")

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    model_name = settings.GEMINI_MODEL_NAME or "gemini-2.0-flash"

    contents: list[types.Content] = []
    for item in history or []:
        role = "user" if item.get("role") == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part(text=item.get("content", ""))]))
    contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))

    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=0.3,
        max_output_tokens=1024,
    )

    started = time.perf_counter()
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=config,
        )
    except TimeoutError as exc:
        raise GeminiTimeoutError(str(exc)) from exc
    except Exception as exc:
        raise GeminiError(str(exc)) from exc

    latency_ms = int((time.perf_counter() - started) * 1000)
    usage = getattr(response, "usage_metadata", None)
    candidate = response.candidates[0] if getattr(response, "candidates", None) else None
    finish_reason = str(getattr(candidate, "finish_reason", "")) if candidate else ""
    return GeminiResult(
        text=(getattr(response, "text", "") or "").strip(),
        tokens_in=int(getattr(usage, "prompt_token_count", 0) or 0),
        tokens_out=int(getattr(usage, "candidates_token_count", 0) or 0),
        latency_ms=latency_ms,
        model_used=model_name,
        content_filtered=finish_reason.upper() in {"SAFETY", "BLOCKLIST", "PROHIBITED_CONTENT"},
    )