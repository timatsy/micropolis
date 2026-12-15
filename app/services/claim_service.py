import json
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select

from app.agent.claim_review import review_claim
from app.config.products import EVENTS
from app.agent.graph import claim_graph, photo_graph
from app.agent.vision import prepare_photo
from app.models.event import Event
from app.services.policy_service import lookup, view
from app.services.product_service import ensure_user
from app.utils.helpers import save_bytes, today

def event_view(row):
    return dict(id=row.id, **json.loads(row.result))

def event_for_user(db, event_id, user_id):
    row = db.get(Event, event_id)
    if row is None:
        raise HTTPException(404, "Событие не найдено.")
    if row.submitted_by != user_id:
        lookup(db, row.policy_id, user_id)
    return row

def duplicate(db, policy_id, claim):
    return db.scalar(select(Event).where(Event.policy_id == policy_id, Event.event == claim.event,
                                         Event.happened == claim.date.isoformat(), Event.damage == claim.damage)
                     .order_by(Event.id))

def replay(row, user_id, policy):
    if row.submitted_by not in (None, user_id) and policy.user_id != user_id:
        raise HTTPException(409, "Это событие уже было зарегистрировано.")
    return event_view(row)

def process(db, user_id, claim, storage, photo=None):
    if claim.date > today():
        raise HTTPException(422, "Введите дату уже произошедшего события.")
    policy_id = str(claim.policy_id)
    image_analysis = None
    policy = lookup(db, policy_id, user_id, claim.qr_key)
    old = duplicate(db, policy_id, claim)
    if old is not None:
        return replay(old, user_id, policy)
    snapshot = view(policy)
    db.rollback()
    if photo is not None:
        try:
            photo = prepare_photo(photo)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        image_analysis = photo_graph.invoke(dict(photo=photo, consent=claim.vision_consent))["image_analysis"]

    # Complete external requests before taking the SQLite write lock.
    review = review_claim(snapshot, claim, image_analysis) if claim.analyze else None
    if review and review["damage_conflict"]:
        raise HTTPException(422, "GigaChat обнаружил разные суммы ущерба. Уточните сумму или отключите анализ.")
    if review and review["event"] != claim.event:
        suggested = EVENTS[review["event"]]
        raise HTTPException(422, f"По данным GigaChat подходит вид «{suggested}». Проверьте выбор или отключите анализ.")

    db.connection().exec_driver_sql("BEGIN IMMEDIATE")
    policy = lookup(db, policy_id, user_id, claim.qr_key)
    old = duplicate(db, policy_id, claim)
    if old is not None:
        return replay(old, user_id, policy)
    result = claim_graph.invoke(dict(policy=view(policy), event=claim.event,
                                    happened=claim.date.isoformat(), damage=claim.damage,
                                    image_analysis=image_analysis, review=review))["result"]
    event_id = str(uuid4())
    filename = f"{event_id}.jpg" if photo is not None else None
    ensure_user(db, user_id)
    row = Event(id=event_id, policy_id=policy_id, submitted_by=user_id, event=claim.event,
                happened=claim.date.isoformat(), damage=claim.damage, description=claim.description,
                photo_path=filename, result=json.dumps(result, ensure_ascii=False))
    db.add(row)
    if result["approved"]:
        policy.paid = 1
    response = event_view(row)
    path = storage / "uploads" / filename if filename else None
    if path:
        save_bytes(path, photo)
    try:
        db.commit()
    except Exception:
        if path:
            path.unlink(missing_ok=True)
        raise
    return response
