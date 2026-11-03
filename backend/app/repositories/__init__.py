"""
Repositories registry.
"""

from app.repositories.lead import LeadRepository
from app.repositories.quiz import QuizRepository
from app.repositories.referral import ReferralRepository
from app.repositories.transaction import TransactionRepository
from app.repositories.user import UserRepository

__all__ = [
    "LeadRepository",
    "QuizRepository",
    "ReferralRepository",
    "TransactionRepository",
    "UserRepository",
]
