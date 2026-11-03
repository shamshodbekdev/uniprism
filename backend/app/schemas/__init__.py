"""
Schemas registry.
"""

from app.schemas.auth import TelegramLoginRequest, TelegramLoginResponse
from app.schemas.lead import LeadCreateRequest, LeadListResponse, LeadPublic
from app.schemas.quiz import (
    QuizLeaderboardEntry,
    QuizLeaderboardResponse,
    QuizQuestionPublic,
    QuizSubmitRequest,
    QuizSubmitResponse,
)
from app.schemas.referral import ApplyReferralRequest, ReferralStats
from app.schemas.user import UserPublic, UserUpdateMe
from app.schemas.wallet import (
    TransactionListResponse,
    TransactionPublic,
    WalletSummary,
)

__all__ = [
    "ApplyReferralRequest",
    "LeadCreateRequest",
    "LeadListResponse",
    "LeadPublic",
    "QuizLeaderboardEntry",
    "QuizLeaderboardResponse",
    "QuizQuestionPublic",
    "QuizSubmitRequest",
    "QuizSubmitResponse",
    "ReferralStats",
    "TelegramLoginRequest",
    "TelegramLoginResponse",
    "TransactionListResponse",
    "TransactionPublic",
    "UserPublic",
    "UserUpdateMe",
    "WalletSummary",
]
