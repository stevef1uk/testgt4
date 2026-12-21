"""LLM client.

Primary path: LiteLLM routed through OpenRouter to openai/gpt-oss-120b
(Cerebras provider). Fallback: a single direct OpenRouter HTTP POST when
LiteLLM raises. When LLM_MOCK=true, returns a deterministic string with no
network calls. Prompt text is not defined here (see prompts.py).
"""
from __future__ import annotations

import asyncio
import json
import os
import urllib.request
from typing import Any

LITELLM_MODEL = "openrouter/openai/gpt-oss-120b"
OPENROUTER_MODEL = "openai/gpt-oss-120b"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
PROVIDER_ORDER = ["Cerebras"]
MOCK_REPLY = "MOCK_LLM_RESPONSE"
HTTP_TIMEOUT_SECONDS = 60


def _is_mock() -> bool:
    return os.getenv("LLM_MOCK", "").strip().lower() == "true"


async def _call_litellm(messages: list[dict[str, str]]) -> str:
    import litellm  # imported lazily so mock mode never touches the network stack

    response = await litellm.acompletion(
        model=LITELLM_MODEL,
        messages=messages,
        extra_body={"provider": {"order": PROVIDER_ORDER}},
    )
    content = response.choices[0].message.content
    if not isinstance(content, str):
        raise ValueError("LiteLLM returned no text content")
    return content


def _call_openrouter_http(messages: list[dict[str, str]]) -> str:
    api_key = os.getenv("OPENROUTER_API_KEY", "")
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": messages,
        "provider": {"order": PROVIDER_ORDER},
    }
    request = urllib.request.Request(
        OPENROUTER_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as resp:
        body: dict[str, Any] = json.loads(resp.read().decode("utf-8"))
    content = body["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise ValueError("OpenRouter returned no text content")
    return content


async def call_llm(messages: list[dict[str, str]]) -> str:
    """Return the assistant text for a chat-completion message list."""
    if _is_mock():
        return MOCK_REPLY
    try:
        return await _call_litellm(messages)
    except Exception:
        # Exactly one HTTP fallback attempt after LiteLLM fails.
        return await asyncio.to_thread(_call_openrouter_http, messages)


def complete_sync(messages: list[dict[str, str]]) -> str:
    """Synchronous completion adapter matching chat_service.CompletionFn.

    Runs call_llm to completion on a fresh event loop. Intended for sync
    FastAPI handlers, which run in a worker thread with no active loop.
    """
    return asyncio.run(call_llm(messages))