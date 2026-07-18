"""POST /chat — natural-language billing Q&A (mounted at the app root)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas import ApiResponse, ChatRequest, ok
from app.db.session import get_db
from app.services.ai_client import get_ai_client
from app.services.chat import answer_question

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ApiResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ApiResponse:
    answer = answer_question(db, payload.question, get_ai_client())
    return ok({"answer": answer.answer, "model": answer.model})
