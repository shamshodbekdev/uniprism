"""
Model registry — import all models here so Alembic & SQLAlchemy find them.
"""

from app.models.base import Base, TimestampMixin
from app.models.essay import EssayAudit
from app.models.lead import Lead
from app.models.payment import PaymentRequest
from app.models.portfolio import Portfolio
from app.models.promo import PromoCode, PromoRedemption
from app.models.quiz import QuizAttempt, QuizQuestion
from app.models.referral import Referral
from app.models.sample_essay import SampleEssay
from app.models.social import DirectMessage, Friendship, UserRating
from app.models.speaking import SpeakingSession
from app.models.transaction import CoinTransaction
from app.models.university import University
from app.models.user import User

__all__ = [
    "Base",
    "CoinTransaction",
    "DirectMessage",
    "EssayAudit",
    "Friendship",
    "Lead",
    "PaymentRequest",
    "Portfolio",
    "PromoCode",
    "PromoRedemption",
    "QuizAttempt",
    "QuizQuestion",
    "Referral",
    "SampleEssay",
    "SpeakingSession",
    "TimestampMixin",
    "University",
    "User",
    "UserRating",
]
