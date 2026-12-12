from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from app.config.settings import HOST, PORT, ROOT, STORAGE
from app.models.database import initialize, make_engine
from app.routers import account, cart, checkout, events, metrics, policy, products
from app.services.account_service import ACCOUNT_COOKIE, BROWSER_COOKIE, session_context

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
        original = request.cookies.get(BROWSER_COOKIE)
        user_id, account_session = await run_in_threadpool(
            session_context, engine, original, request.cookies.get(ACCOUNT_COOKIE)
        )
        request.state.user_id = user_id
        request.state.account_session = account_session
        response = await call_next(request)
        if account_session is None and original != user_id:
            response.set_cookie(BROWSER_COOKIE, user_id, httponly=True, samesite="strict",
                                secure=request.url.scheme == "https", max_age=31536000)
        return response

    for router in (account, products, cart, checkout, policy, events, metrics):
        app.include_router(router.router)

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(ROOT / "frontend" / "index.html")

    @app.get("/claim", include_in_schema=False)
    def claim_page():
        return FileResponse(ROOT / "frontend" / "claim.html")

    @app.get("/ui/metrics.html", include_in_schema=False)
    def old_metrics_page(request: Request):
        query = request.url.query
        return RedirectResponse("/ui/profile.html" + ("?" + query if query else ""))

    app.mount("/ui", StaticFiles(directory=ROOT / "frontend", html=True), name="ui")
    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)
