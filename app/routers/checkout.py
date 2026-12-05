from fastapi import APIRouter, Request
from app.routers.dependencies import Db
from app.schemas.policy import CheckoutRequest, PolicyView
from app.services.policy_service import issue

router = APIRouter(tags=["Полисы"])

@router.post("/checkout", response_model=PolicyView)
def checkout(data: CheckoutRequest, request: Request, db: Db):
    return issue(db, request.state.user_id, data.product_id, str(data.request_id), request.app.state.storage)
