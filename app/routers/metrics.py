from fastapi import APIRouter, Request
from app.routers.dependencies import Db
from app.schemas.event import FeedbackRequest
from app.services.metric_service import profile_summary, record, summary

router = APIRouter(prefix="/metrics", tags=["Метрики"])

@router.get("")
def metrics(db: Db):
    return summary(db)

@router.get("/profile")
def profile(request: Request, db: Db):
    return profile_summary(db, request.state.user_id)


@router.post("")
def feedback(data: FeedbackRequest, request: Request, db: Db):
    return record(db, request.state.user_id, data)
