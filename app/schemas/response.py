from typing import Literal
from pydantic import BaseModel

class Citation(BaseModel):
    clause: str
    text: str

class VisionResult(BaseModel):
    source: Literal["demo", "gigachat"]
    description: str

class Decision(BaseModel):
    id: str
    approved: bool
    amount: int
    citations: list[Citation]
    explanation: str = ""
    image_analysis: VisionResult | None = None
