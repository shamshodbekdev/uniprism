"""University model for QS Top 100 with full details."""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class University(Base):
    """A university with full details from QS Top 100."""

    __tablename__ = "universities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    qs_rank: Mapped[int | None] = mapped_column(Integer, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    city: Mapped[str | None] = mapped_column(String(128))
    founded: Mapped[int | None] = mapped_column(Integer)
    type: Mapped[str | None] = mapped_column(String(64))

    # Full details
    fields: Mapped[str | None] = mapped_column(Text)
    famous_for: Mapped[str | None] = mapped_column(Text)
    admission_requirements: Mapped[str | None] = mapped_column(Text)
    language_requirements: Mapped[str | None] = mapped_column(Text)
    tuition: Mapped[str | None] = mapped_column(Text)
    financial_aid: Mapped[str | None] = mapped_column(Text)
    international_opportunities: Mapped[str | None] = mapped_column(Text)
    additional: Mapped[str | None] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(String(512))

    # 4 images from Wikimedia
    images: Mapped[list[str]] = mapped_column(JSONB, default=list)

    # Meta
    logo_url: Mapped[str | None] = mapped_column(String(512))
    description: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<University #{self.qs_rank} {self.name}>"
