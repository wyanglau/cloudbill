"""Natural-language billing Q&A."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.services.ai_client import AIClient
from app.services.context import build_billing_context

MAX_QUESTION_LENGTH = 2000
FALLBACK_MODEL_NAME = "fallback"

SYSTEM_PROMPT = (
    "You are CloudBill, a cloud-billing analyst for a small business. Answer the user's "
    "question using ONLY the billing context provided. Be concise and use plain English. "
    "Quote dollar figures with two decimals. If the context cannot answer the question, "
    "say exactly what data is missing instead of guessing. Never invent numbers."
)


class InvalidQuestionError(ValueError):
    """User question failed validation."""


@dataclass(frozen=True)
class ChatAnswer:
    answer: str
    model: str


def answer_question(db: Session, question: str, ai: AIClient | None) -> ChatAnswer:
    cleaned = (question or "").strip()
    if not cleaned:
        raise InvalidQuestionError("Question must not be empty.")
    if len(cleaned) > MAX_QUESTION_LENGTH:
        raise InvalidQuestionError(
            f"Question is too long ({len(cleaned)} chars; max {MAX_QUESTION_LENGTH})."
        )

    context = build_billing_context(db)
    if ai is None:
        return ChatAnswer(answer=_fallback_answer(context), model=FALLBACK_MODEL_NAME)

    user_prompt = f"Billing context:\n{context}\n\nQuestion: {cleaned}"
    return ChatAnswer(answer=ai.complete(SYSTEM_PROMPT, user_prompt), model=ai.model)


def _fallback_answer(context: str) -> str:
    return (
        "AI answers are disabled because ANTHROPIC_API_KEY is not set. "
        "Here is a summary of your billing data instead:\n\n" + context
    )
