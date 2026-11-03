"""Manual payment request — user submits receipt, admin approves."""

from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class PaymentRequest(Base):
    __tablename__ = "payment_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), nullable=False, index=True
    )
    package_id: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # "pack_10", "pack_50", "pack_100"
    amount_som: Mapped[int] = mapped_column(Integer, nullable=False)  # 10000, 50000, 100000
    coins: Mapped[int] = mapped_column(Integer, nullable=False)  # 10, 50, 100
    receipt_url: Mapped[str] = mapped_column(Text, nullable=False)  # /uploads/receipts/xxx.jpg
    status: Mapped[str] = mapped_column(
        String(16), default="PENDING", nullable=False, index=True
    )  # PENDING, APPROVED, REJECTED
    admin_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)  # admin telegram_id
    reviewed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now(), nullable=False
    )
