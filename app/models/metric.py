from sqlalchemy import Boolean, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.models.database import Base

class Metric(Base):
    __tablename__ = "metrics"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id"))
    understood: Mapped[bool] = mapped_column(Boolean)
    verdict_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    score: Mapped[int]
    feedback: Mapped[str] = mapped_column(Text)
