"""Envelope schema used by every JSON endpoint, plus request models."""

from typing import Any

from pydantic import BaseModel, Field

from app.services.chat import MAX_QUESTION_LENGTH


class ApiResponse(BaseModel):
    success: bool
    data: Any | None = None
    error: str | None = None
    meta: dict[str, Any] | None = None


def ok(data: Any = None, meta: dict[str, Any] | None = None) -> ApiResponse:
    return ApiResponse(success=True, data=data, meta=meta)


def fail(error: str) -> ApiResponse:
    return ApiResponse(success=False, error=error)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_LENGTH)
