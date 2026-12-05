from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.config.settings import MAX_PHOTO_BYTES
from app.routers.dependencies import Db
from app.schemas.event import ClaimRequest
from app.schemas.response import Decision
from app.services.claim_service import event_for_user, event_view, process

router = APIRouter(prefix="/events", tags=["События"])
MAX_MULTIPART_BYTES = MAX_PHOTO_BYTES + 32 * 1024

async def bounded_stream(request):
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_MULTIPART_BYTES:
            raise MultiPartException("Слишком большой запрос.")
        yield chunk

async def claim_input(request):
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type == "application/json":
        try:
            return ClaimRequest.model_validate(await request.json()), None
        except ValueError as exc:
            raise HTTPException(422, "Проверьте поля обращения.") from exc
    if content_type != "multipart/form-data":
        raise HTTPException(415, "Ожидается JSON или форма с фотографией.")
    try:
        form = await MultiPartParser(request.headers, bounded_stream(request), max_files=1, max_fields=7,
                                    max_part_size=8192).parse()
    except MultiPartException as exc:
        status = 413 if exc.message == "Слишком большой запрос." else 422
        raise HTTPException(status, exc.message) from exc
    try:
        values = {key: value for key, value in form.items() if isinstance(value, str)}
        values["damage"] = int(values.get("damage", ""))
        entry = form.get("photo")
        photo = await entry.read(MAX_PHOTO_BYTES + 1) if isinstance(entry, UploadFile) and entry.filename else None
        if photo is not None and len(photo) > MAX_PHOTO_BYTES:
            raise HTTPException(413, "Загрузите фотографию размером до 5 МБ.")
        return ClaimRequest.model_validate(values), photo
    except (ValueError, ValidationError) as exc:
        raise HTTPException(422, "Проверьте поля обращения.") from exc
    finally:
        await form.close()

@router.post("/claim", response_model=Decision, openapi_extra={"requestBody": {"required": True, "content": {
    "application/json": {"schema": ClaimRequest.model_json_schema()},
    "multipart/form-data": {"schema": {
        "type": "object",
        "properties": {**ClaimRequest.model_json_schema()["properties"],
                       "photo": {"type": "string", "format": "binary"}},
        "required": ["policy_id", "event", "date", "damage"],
    }},
}}})
async def claim(request: Request, db: Db):
    data, photo = await claim_input(request)
    return await run_in_threadpool(process, db, request.state.user_id, data, request.app.state.storage, photo)

@router.get("/{event_id}", response_model=Decision)
def decision(event_id: UUID, request: Request, db: Db):
    return event_view(event_for_user(db, str(event_id), request.state.user_id))
