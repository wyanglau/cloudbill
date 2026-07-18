from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas import ApiResponse, ok
from app.db.session import get_db
from app.services.ai_client import get_ai_client
from app.services.digest import generate_weekly_digest

router = APIRouter(tags=["digest"])


@router.get("/digest/weekly", response_model=ApiResponse)
def weekly_digest(db: Session = Depends(get_db)) -> ApiResponse:
    digest = generate_weekly_digest(db, get_ai_client())
    return ok(digest.to_dict())
