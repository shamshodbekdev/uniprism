"""Portfolio model for real student profiles at universities."""

from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Portfolio(Base):
    """A real student portfolio at a university."""

    __tablename__ = "portfolios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    university_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("universities.id", ondelete="CASCADE"), index=True
    )
    student_name: Mapped[str] = mapped_column(String(128), nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(String(512))
    major: Mapped[str] = mapped_column(String(128), nullable=False)
    degree_level: Mapped[str] = mapped_column(String(16), nullable=False)
    graduation_year: Mapped[int | None] = mapped_column(Integer)
    gpa: Mapped[float | None] = mapped_column(Float)
    sat_total: Mapped[int | None] = mapped_column(Integer)
    ielts: Mapped[float | None] = mapped_column(Float)
    toefl: Mapped[int | None] = mapped_column(Integer)
    extracurriculars: Mapped[list[str]] = mapped_column(JSONB, default=list)
    awards: Mapped[list[str]] = mapped_column(JSONB, default=list)
    essay_excerpt: Mapped[str | None] = mapped_column(Text)
    advice: Mapped[str | None] = mapped_column(Text)
    scholarship_name: Mapped[str | None] = mapped_column(String(255))
    scholarship_amount: Mapped[int | None] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<Portfolio {self.student_name} @ {self.university_id}>"
