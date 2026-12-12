from pydantic import BaseModel, Field

class CartRequest(BaseModel):
    product_id: str = Field(min_length=1, max_length=48)

class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=300)

class ProductView(BaseModel):
    id: str
    name: str
    category: str
    price: int
    premium: int
    limit: int
    explanation: list[str]
    event_types: list[str]
