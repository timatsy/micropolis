from fastapi import APIRouter, Request
from app.routers.dependencies import Db
from app.schemas.product import CartRequest, ProductView
from app.services.product_service import cart, change_cart

router = APIRouter(prefix="/cart", tags=["Корзина"])

@router.get("", response_model=list[ProductView])
def list_items(request: Request, db: Db):
    return cart(db, request.state.user_id)

@router.post("", response_model=list[ProductView])
def add_item(data: CartRequest, request: Request, db: Db):
    return change_cart(db, request.state.user_id, data.product_id, True)

@router.delete("/{product_id}", response_model=list[ProductView])
def remove_item(product_id: str, request: Request, db: Db):
    return change_cart(db, request.state.user_id, product_id, False)
