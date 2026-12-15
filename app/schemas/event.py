from datetime import date
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, Field, StringConstraints

class ClaimRequest(BaseModel):
    policy_id: UUID
    product: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    event: Literal["drop", "liquid", "theft", "loss", "wear", "defect", "other", "breakdown", "cancellation", "missed", "refund", "puncture", "delivery_damage"]
    date: date
    damage: int = Field(strict=True, ge=0, le=1_000_000_000)
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
    qr_key: str = Field(default="", max_length=64)

class FeedbackRequest(BaseModel):
    event_id: UUID
    understood: bool
    score: int = Field(strict=True, ge=1, le=5)
    verdict_correct: bool | None = None
    feedback: str = Field(default="", max_length=500)
