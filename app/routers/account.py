from fastapi import APIRouter, HTTPException, Request, Response

from app.models.account import Account
from app.routers.dependencies import Db
from app.schemas.account import Credentials, RegisterRequest
from app.services import account_service

router = APIRouter(prefix="/auth", tags=["Аккаунт"])


def set_session(request, response, token):
    response.set_cookie(account_service.ACCOUNT_COOKIE, token, httponly=True,
                        secure=request.url.scheme == "https", samesite="strict",
                        max_age=account_service.SESSION_AGE)


@router.get("/me")
def profile(request: Request, db: Db):
    if request.state.account_session is None:
        return {"account": None}
    return {"account": account_service.account_view(db.get(Account, request.state.user_id))}


@router.post("/register", status_code=201)
def register(data: RegisterRequest, request: Request, response: Response, db: Db):
    if request.state.account_session is not None:
        raise HTTPException(409, "Вы уже вошли в аккаунт.")
    profile, token = account_service.register(db, request.state.user_id, data)
    set_session(request, response, token)
    return {"account": profile}


@router.post("/login")
def login(data: Credentials, request: Request, response: Response, db: Db):
    if request.state.account_session is not None:
        raise HTTPException(409, "Вы уже вошли в аккаунт.")
    profile, token = account_service.login(db, data)
    set_session(request, response, token)
    return {"account": profile}


@router.post("/logout")
def logout(request: Request, response: Response, db: Db):
    if request.state.account_session is not None:
        account_service.logout(db, request.state.account_session)
    response.delete_cookie(account_service.ACCOUNT_COOKIE, httponly=True, samesite="strict",
                           secure=request.url.scheme == "https")
    return {"account": None}
