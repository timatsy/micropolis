from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles




from app.config.settings import HOST, PORT, ROOT, STORAGE
from app.models.database import initialize, make_engine
from app.routers import cart, checkout, events, metrics, policy, products
from app.utils.helpers import browser_token

COOKIE = "micropolis_session"

def create_app(engine=None, storage=STORAGE):
    if engine is None:
        engine = make_engine()

    @asynccontextmanager
    async def lifespan(app):
        initialize(engine)
        yield

    app = FastAPI(title="Страховка в один клик", lifespan=lifespan)
    app.state.engine = engine
    app.state.storage = storage

    @app.middleware("http")
    async def session(request: Request, call_next):
        original = request.cookies.get(COOKIE)
        token = browser_token(original)
        request.state.user_id = token
        response = await call_next(request)
        if original != token:
            response.set_cookie(COOKIE, token, httponly=True, samesite="strict",
                                secure=request.url.scheme == "https", max_age=31536000)
        return response

    for router in (products, cart, checkout, policy, events, metrics):
        app.include_router(router.router)

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(ROOT / "frontend" / "index.html")

    @app.get("/claim", include_in_schema=False)
    def claim_page():
        return FileResponse(ROOT / "frontend" / "claim.html")

    app.mount("/ui", StaticFiles(directory=ROOT / "frontend", html=True), name="ui")
    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)
