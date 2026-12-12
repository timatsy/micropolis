from hashlib import pbkdf2_hmac, sha256
from hmac import compare_digest
from secrets import token_bytes, token_urlsafe
from time import time

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.account import Account, AccountSession
from app.services.product_service import ensure_user
from app.utils.helpers import browser_token

SESSION_AGE = 30 * 24 * 60 * 60
BROWSER_COOKIE = "micropolis_session"
ACCOUNT_COOKIE = "micropolis_account"


def digest(value):
    return sha256(value.encode()).hexdigest()


def password_hash(password, salt):
    return pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def session_context(engine, original, account_token):
    anonymous_id = browser_token(original)
    if not original and not account_token:
        return anonymous_id, None
    with Session(engine) as db:
        if account_token and len(account_token) == 43:
            active = db.get(AccountSession, digest(account_token))
            if active is not None and active.expires_at > time():
                return active.user_id, active.token_hash
        if original == anonymous_id and db.get(Account, anonymous_id) is not None:
            anonymous_id = browser_token(None)
    return anonymous_id, None


def account_view(account):
    return {"name": account.name, "email": account.email}


def start_session(db, account):
    token = token_urlsafe(32)
    db.add(AccountSession(token_hash=digest(token), user_id=account.user_id,
                          expires_at=int(time()) + SESSION_AGE))
    return token


def register(db, user_id, data):
    password = data.password.get_secret_value()
    if not 8 <= len(password) <= 128:
        raise HTTPException(422, "Пароль должен содержать от 8 до 128 символов.")
    salt = token_bytes(16)
    hashed = password_hash(password, salt)
    db.connection().exec_driver_sql("BEGIN IMMEDIATE")
    if db.get(Account, user_id) is not None:
        raise HTTPException(409, "Аккаунт уже зарегистрирован.")
    ensure_user(db, user_id)
    account = Account(user_id=user_id, name=data.name, email=data.email.casefold(),
                      salt=salt, password_hash=hashed)
    db.add(account)
    try:
        db.flush()
        token = start_session(db, account)
        profile = account_view(account)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Этот email уже зарегистрирован.") from exc
    return profile, token


def login(db, data):
    password = data.password.get_secret_value()
    if not 8 <= len(password) <= 128:
        raise HTTPException(401, "Неверный email или пароль.")
    account = db.scalar(select(Account).where(Account.email == data.email.casefold()))
    candidate = password_hash(password, account.salt if account else bytes(16))
    if account is None or not compare_digest(candidate, account.password_hash):
        raise HTTPException(401, "Неверный email или пароль.")
    token = start_session(db, account)
    profile = account_view(account)
    db.commit()
    return profile, token


def logout(db, token_hash):
    row = db.get(AccountSession, token_hash)
    if row is not None:
        db.delete(row)
        db.commit()
