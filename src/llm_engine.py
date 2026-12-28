"""OpenAI Responses API LLM engine for context-aware voice assistant replies."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from openai import OpenAI

from config import Settings, load_settings
from src.speech_to_text import VoxAIError, create_openai_client, map_openai_error

logger = logging.getLogger("voxai.llm")


@dataclass(frozen=True)
class LLMResult:
    """Result from the LLM generation stage."""

    text: str
    latency_ms: float
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None


def _extract_response_text(response: object) -> str:
    """Extract generated assistant text cleanly from a Responses API payload."""
    output_text = getattr(response, "output_text", None)
    if isinstance(output_text, str) and output_text.strip():
        return output_text.strip()

    # Fallback traversal for nested output message blocks.
    parts: list[str] = []
    for item in getattr(response, "output", []) or []:
        if getattr(item, "type", None) != "message":
            continue
        for content in getattr(item, "content", []) or []:
            text_val = getattr(content, "text", None)
            if isinstance(text_val, str) and text_val.strip():
                parts.append(text_val.strip())
    return "\n".join(parts).strip()


def generate_response(
    user_message: str,
    conversation_history: list[dict[str, str]] | None = None,
    settings: Settings | None = None,
    client: OpenAI | None = None,
) -> LLMResult:
    """Send transcribed text and session context to the OpenAI Responses API.

    Uses the configured LLM model (default: ``gpt-6-luna``). Raises VoxAIError
    if generation fails or returns empty text—never substitutes fake text.
    """
    cleaned_user_message = (user_message or "").strip()
    if not cleaned_user_message:
        raise VoxAIError(
            "Cannot generate a response for an empty transcription.",
            code="empty_prompt",
            stage="llm",
        )

    cfg = settings or load_settings()
    api_client = client if client is not None else create_openai_client(cfg)

    input_messages: list[dict[str, str]] = []
    for msg in conversation_history or []:
        role = msg.get("role", "").strip()
        content = msg.get("content", "").strip()
        if role in {"user", "assistant"} and content:
            input_messages.append({"role": role, "content": content})
    input_messages.append({"role": "user", "content": cleaned_user_message})

    request_kwargs: dict[str, object] = {
        "model": cfg.llm_model,
        "instructions": cfg.system_prompt,
        "input": input_messages,
        "max_output_tokens": cfg.llm_max_output_tokens,
    }
    if cfg.llm_reasoning_effort in {"none", "low", "medium", "high"}:
        request_kwargs["reasoning"] = {"effort": cfg.llm_reasoning_effort}

    start = time.perf_counter()
    try:
        response = api_client.responses.create(**request_kwargs)
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        logger.warning("LLM failed after %.1f ms: %s", elapsed_ms, type(exc).__name__)
        raise map_openai_error(exc, stage="llm") from exc

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    reply_text = _extract_response_text(response)
    if not reply_text:
        raise VoxAIError(
            "The AI model returned an empty response. Please try asking again.",
            code="empty_llm_response",
            stage="llm",
        )

    usage = getattr(response, "usage", None)
    input_tokens = getattr(usage, "input_tokens", None) if usage is not None else None
    output_tokens = getattr(usage, "output_tokens", None) if usage is not None else None

    logger.info(
        "LLM succeeded via %s in %.1f ms (%d chars)",
        cfg.llm_model,
        elapsed_ms,
        len(reply_text),
    )
    return LLMResult(
        text=reply_text,
        latency_ms=round(elapsed_ms, 2),
        model=cfg.llm_model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
