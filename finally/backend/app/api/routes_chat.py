"""Chat route for the FinAlly assistant.

POST /api/chat delegates to the chat service. The completion function and the
state provider are FastAPI dependencies so they can be overridden in tests
(LLM_MOCK=true) without touching this module.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.llm import chat_service

router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[dict[str, Any]] = Field(default_factory=list)


class ChatResponse(BaseModel):
    reply: str


def get_completion() -> chat_service.CompletionFn:
    raise NotImplementedError("completion provider must be wired at app startup")


def get_state() -> Callable[[], tuple[Mapping[str, float], Mapping[str, Any]]]:
    raise NotImplementedError("state provider must be wired at app startup")


@router.post("/chat", response_model=ChatResponse, status_code=200)
def post_chat(
    body: ChatRequest,
    completion: chat_service.CompletionFn = Depends(get_completion),
    state: Callable[[], tuple[Mapping[str, float], Mapping[str, Any]]] = Depends(get_state),
) -> ChatResponse:
    prices, portfolio = state()
    reply = chat_service.respond(completion, body.history, body.message, prices, portfolio)
    return ChatResponse(reply=reply)