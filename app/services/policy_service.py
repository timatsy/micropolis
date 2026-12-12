import json
from hmac import compare_digest

from fastapi import HTTPException
from sqlalchemy import select

from app.agent.graph import policy_graph
from app.models.account import Account
from app.models.policy import Policy
from app.models.user import CartItem
from app.services.product_service import ensure_user, offer
from app.utils.helpers import save_bytes, today


def view(policy):
    return {
        **json.loads(policy.snapshot),
        "paid": bool(policy.paid),
        "docx_url": f"/policy/{policy.id}",
        "qr_url": f"/policy/{policy.id}/qr",
    }


def lookup(db, policy_id, user_id, qr_key=""):
    policy = db.get(Policy, policy_id)
    if policy is not None:
        if policy.user_id in (None, user_id):
            return policy
        secret = view(policy).get("claim_key", "")
        if secret and qr_key and compare_digest(secret.encode(), qr_key.encode()):
            return policy
    raise HTTPException(404, "Полис с таким номером не найден.")


def issue(db, user_id, sku, request_id, storage):
    db.connection().exec_driver_sql("BEGIN IMMEDIATE")
    existing = db.get(Policy, request_id)
    if existing is not None:
        if existing.user_id != user_id or view(existing)["product"] != sku:
            raise HTTPException(409, "Номер оформления уже использован.")
        return view(existing)
    data = offer(db, sku)
    if db.get(CartItem, (user_id, sku)) is None:
        raise HTTPException(409, "Добавьте товар в корзину перед оформлением.")

    account = db.get(Account, user_id)
    holder = {
        "name": account.name if account else "Гость (неавторизованный пользователь)",
        "email": account.email if account else "Не указан",
    }

    result = policy_graph.invoke(
        dict(
            offer=data,
            request_id=request_id,
            start=today().isoformat(),
            holder=holder,
        )
    )
    snapshot = result["policy"]
    ensure_user(db, user_id)
    row = Policy(
        id=request_id,
        user_id=user_id,
        snapshot=json.dumps(snapshot, ensure_ascii=False),
        paid=0,
    )
    db.add(row)
    db.delete(db.get(CartItem, (user_id, sku)))
    file_path = storage / "policies" / f"{request_id}.docx"
    save_bytes(file_path, result["docx"])
    try:
        db.commit()
    except Exception:
        file_path.unlink(missing_ok=True)
        raise
    return view(row)


def policies(db, user_id):
    rows = db.scalars(select(Policy).where(Policy.user_id == user_id))
    return [view(row) for row in rows]
