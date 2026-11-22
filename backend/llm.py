"""Async streaming client for an OpenAI-compatible chat API.

The key is read from the environment at call time and sent only as a Bearer
token. This module does not log the prompt or the key.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator

import httpx

from backend.config import get_settings

logger = logging.getLogger("academy.chat")
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

MAX_ATTEMPTS = 3
TIMEOUT = httpx.Timeout(60.0, connect=10.0)


class MissingApiKeyError(Exception):
    """Raised when OPENAI_API_KEY is not configured."""


def public_error(exc: Exception) -> str:
    text = str(exc)
    lowered = text.lower()
    if "bearer " in lowered or "api key" in lowered or "sk-" in text:
        return "The language model API returned an error."
    cleaned = text.strip()
    return cleaned[:300] or "The language model API returned an error."


def log_call(
    *,
    model: str,
    latency_ms: int,
    retries: int,
    chunks: int,
    class_key: str,
    status: str,
) -> None:
    logger.info(
        json.dumps(
            {
                "ts": round(time.time(), 3),
                "level": "INFO",
                "model": model,
                "latency_ms": latency_ms,
                "retries": retries,
                "chunks": chunks,
                "class_key": class_key,
                "status": status,
            }
        )
    )


async def _request_deltas(
    messages: list[dict], model: str, api_key: str, base_url: str, json_mode: bool = True
) -> AsyncIterator[str]:
    url = f"{base_url}/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
        "stream": True,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        async with client.stream(
            "POST",
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        ) as response:
            if response.status_code >= 400:
                body = (await response.aread()).decode("utf-8", "replace")
                message = "The language model API returned an error."
                try:
                    parsed = json.loads(body)
                    message = parsed.get("error", {}).get("message", message)
                except json.JSONDecodeError:
                    if body.strip():
                        message = body.strip()[:300]
                raise RuntimeError(public_error(RuntimeError(message)))
            async for line in response.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    parsed = json.loads(data)
                    delta = parsed["choices"][0].get("delta", {}).get("content")
                except (KeyError, IndexError, TypeError, json.JSONDecodeError):
                    continue
                if delta:
                    yield delta


async def stream_chat(messages: list[dict], json_mode: bool = True) -> AsyncIterator[str]:
    """Yield content deltas. Retry only when a try fails before the first delta."""
    settings = get_settings()
    if not settings["api_key"]:
        raise MissingApiKeyError(
            "OPENAI_API_KEY is not set. Add it to the project .env file and restart the API."
        )
    last_error: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        emitted = False
        try:
            async for delta in _request_deltas(
                messages, settings["model"], settings["api_key"], settings["base_url"], json_mode
            ):
                emitted = True
                yield delta
            return
        except MissingApiKeyError:
            raise
        except (httpx.HTTPError, RuntimeError) as exc:
            last_error = exc
            if emitted or attempt == MAX_ATTEMPTS - 1:
                raise RuntimeError(public_error(exc)) from exc
            await asyncio.sleep(2**attempt)
    raise RuntimeError(public_error(last_error or RuntimeError("The language model API returned an error.")))
