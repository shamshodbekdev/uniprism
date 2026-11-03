"""
Model registry — import all models here so Alembic & SQLAlchemy find them.
"""

from app.models.base import Base, TimestampMixin
from app.models.essay import EssayAudit
from app.models.lead import Lead
from app.models.payment import PaymentRequest
from app.models.quiz import QuizAttempt, QuizQuestion
from app.models.referral import Referral
from app.models.sample_essay import SampleEssay
from app.models.social import DirectMessage, Friendship, UserRating
from app.models.transaction import CoinTransaction
from app.models.user import User

__all__ = [
    "Base",
    "CoinTransaction",
    "DirectMessage",
    "EssayAudit",
    "Friendship",
    "Lead",
    "PaymentRequest",
    "QuizAttempt",
    "QuizQuestion",
    "Referral",
    "SampleEssay",
    "TimestampMixin",
    "User",
    "UserRating",
]
