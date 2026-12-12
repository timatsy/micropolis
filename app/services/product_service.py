from fastapi import HTTPException
from sqlalchemy import select
<<<<<<< HEAD
from app.config.products import CATALOG, DAYS, EVENTS, PLANS, plan_event_types
=======
from app.config.products import CATALOG, DAYS, EVENTS, LIMIT_REDUCTION, PLANS
>>>>>>> 16cd7ff74811c2409d1ff0c8de8e0b2db11509f5
from app.models.product import InsuranceProduct, Product
from app.models.user import CartItem, User
from app.utils.helpers import money

def offer(db, product_id):
    product = db.get(Product, product_id)
    if product is None or product_id not in CATALOG:
        raise HTTPException(404, "Товар не найден.")
    plan = db.get(InsuranceProduct, product.insurance_id)
    limit = max(0, product.price - LIMIT_REDUCTION)
    coverage = PLANS[plan.id][1]
    covered = ", ".join(EVENTS[key].lower() for key in coverage)
    return dict(id=product.id, name=product.name, price=product.price, category=product.category,
                premium=plan.premium, limit=limit, terms=plan.terms, coverage=coverage,
                event_types=plan_event_types(plan.id), explanation=[
                    f"За {money(plan.premium)} полис на {DAYS} дней покрывает следующие события: {covered}.",
                    f"Выплата покрывает подтверждённый ущерб в пределах {money(limit)}.",
                    plan.terms["3"],
                ])

def catalog(db):
    return [offer(db, sku) for sku in CATALOG]

def ensure_user(db, user_id):
    if db.get(User, user_id) is None:
        db.add(User(id=user_id))
        db.flush()

def cart(db, user_id):
    ids = db.scalars(select(CartItem.product_id).where(CartItem.user_id == user_id,
                                                     CartItem.product_id.in_(CATALOG))
                     .order_by(CartItem.product_id))
    return [offer(db, sku) for sku in ids]

def change_cart(db, user_id, sku, add):
    db.connection().exec_driver_sql("BEGIN IMMEDIATE")
    item = db.get(CartItem, (user_id, sku))
    if add and item is None:
        offer(db, sku)
        ensure_user(db, user_id)
        db.add(CartItem(user_id=user_id, product_id=sku))
    if not add and item is not None:
        db.delete(item)
    db.commit()
    return cart(db, user_id)
