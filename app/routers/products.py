from os import getenv
from fastapi import APIRouter, Response
from app.agent.graph import offer_graph
from app.config.products import EVENTS
from app.routers.dependencies import Db
from app.schemas.product import ProductView, QuestionRequest
from app.services.product_service import catalog, offer
from app.utils.helpers import today

router = APIRouter(tags=["Каталог"])

@router.get("/products", response_model=list[ProductView])
def products(db: Db):
    return catalog(db)

@router.get("/products/{product_id}", response_model=ProductView)
def product(product_id: str, db: Db):
    return offer(db, product_id)

@router.post("/products/{product_id}/explain")
def explain(product_id: str, data: QuestionRequest, db: Db):
    result = offer_graph.invoke(dict(offer=offer(db, product_id), question=data.question))["result"]
    return dict(answer=result["answer"], source=result["source"])

@router.get("/options")
def options(db: Db, response: Response):
    response.headers["Cache-Control"] = "no-store"
    products = [
        {"id": item["id"], "name": item["name"],
         "events": {code: EVENTS[code] for code in item["event_types"]}}
        for item in catalog(db)
    ]
    return dict(events=EVENTS, products=products, today=today().isoformat(), vision_enabled=bool(
        getenv("GIGACHAT_VISION_MODEL") and (getenv("GIGACHAT_CREDENTIALS") or getenv("GIGACHAT_API_KEY"))
    ))
