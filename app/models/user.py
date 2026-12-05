from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.models.database import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(primary_key=True)

class CartItem(Base):
    __tablename__ = "cart_items"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
