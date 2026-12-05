from urllib.parse import urlencode
from uuid import UUID

from fastapi import APIRouter, Request, Response

from app.config.settings import PUBLIC_URL
from app.generators.policy_docx import document
from app.generators.qr_generator import qr_png
from app.routers.dependencies import Db
from app.schemas.policy import PolicyView
from app.services.policy_service import lookup, policies, view
from app.utils.helpers import save_bytes

router = APIRouter(tags=["Полисы"])
PRIVATE = {"Cache-Control": "no-store"}

@router.get("/policies", response_model=list[PolicyView])
def list_policies(request: Request, db: Db):
    return policies(db, request.state.user_id)

@router.get("/policy/{policy_id}")
@router.get("/policies/{policy_id}", include_in_schema=False)
def download(policy_id: UUID, request: Request, db: Db):
    policy = view(lookup(db, str(policy_id), request.state.user_id))
    file_path = request.app.state.storage / "policies" / f"{policy_id}.docx"
    if not file_path.is_file():
        save_bytes(file_path, document(policy))
    return Response(file_path.read_bytes(),
                    media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={**PRIVATE, "Content-Disposition": f'attachment; filename="policy-{policy_id}.docx"'})

@router.get("/policy/{policy_id}/qr")
def get_qr(policy_id: UUID, request: Request, db: Db):
    policy = view(lookup(db, str(policy_id), request.state.user_id))
    base = PUBLIC_URL or str(request.base_url).rstrip("/")
    query = "?" + urlencode({"policy": policy_id})
    fragment = "#" + urlencode({"key": policy["claim_key"]}) if policy.get("claim_key") else ""
    return Response(qr_png(base + "/ui/claim.html" + query + fragment), media_type="image/png", headers=PRIVATE)
