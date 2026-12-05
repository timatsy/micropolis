from uuid import UUID
from pydantic import BaseModel, Field

class CheckoutRequest(BaseModel):
    product_id: str = Field(min_length=1, max_length=48)
    request_id: UUID

class PolicyView(BaseModel):
    id: str
    product: str
    name: str
    premium: int
    limit: int
    deductible: int
    start: str
    end: str
    version: str
    terms: dict[str, str]
    paid: bool
    docx_url: str
    qr_url: str
