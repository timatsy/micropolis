from sqlalchemy import ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.database import Base

class InsuranceProduct(Base):
    __tablename__ = "insurance_products"
    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    terms: Mapped[dict] = mapped_column(JSON)
    premium: Mapped[int]
    limit: Mapped[int]

class Product(Base):
    __tablename__ = "products"
    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    price: Mapped[int]
    category: Mapped[str]
    insurance_id: Mapped[str] = mapped_column(ForeignKey("insurance_products.id"))
