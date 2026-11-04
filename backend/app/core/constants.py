"""
Application-wide constants.
"""

from enum import StrEnum


class CoinPackage(StrEnum):
    """Available coin purchase packages."""

    PACK_10 = "pack_10"
    PACK_50 = "pack_50"
    PACK_100 = "pack_100"


class TransactionReason(StrEnum):
    """Reason for coin transaction."""

    PURCHASE_10 = "PURCHASE_10"
    PURCHASE_50 = "PURCHASE_50"
    PURCHASE_100 = "PURCHASE_100"
    REFERRAL = "REFERRAL"
    ESSAY_AUDIT = "ESSAY_AUDIT"
    MATCH_RATE = "MATCH_RATE"
    GRANT_LIST = "GRANT_LIST"
    FLASH_QUIZ = "FLASH_QUIZ"
    FACULTY_CONNECT = "FACULTY_CONNECT"
    INTERVIEW_EVAL = "INTERVIEW_EVAL"
    EXTRACURRICULAR = "EXTRACURRICULAR"
    ADMIN_GRANT = "ADMIN_GRANT"
    ADMIN_DEDUCT = "ADMIN_DEDUCT"
    PROMO_CODE = "PROMO_CODE"


class LeadStatus(StrEnum):
    """B2B lead status."""

    NEW = "NEW"
    CONTACTED = "CONTACTED"
    QUALIFIED = "QUALIFIED"
    CONVERTED = "CONVERTED"
    LOST = "LOST"


class LeadInterestType(StrEnum):
    """Type of lead interest."""

    ESSAY_MENTOR = "ESSAY_MENTOR"
    SAT_MATH_INTENSIVE = "SAT_MATH_INTENSIVE"
    GENERAL = "GENERAL"


# Coin costs
COST_ESSAY_AUDIT = 50
COST_MATCH_RATE = 30
COST_GRANT_LIST = 20

# Rewards
REWARD_REFERRAL = 25

# Referral anti-fraud
# A referral code can only be applied by an account created within this window.
REFERRAL_APPLY_WINDOW_HOURS = 72
# Max rewarded referrals per inviter in a rolling 24h window. Extra referrals
# stay "pending" and are rewarded on a later check once the window frees up.
REFERRAL_DAILY_REWARD_CAP = 30
REWARD_FLASH_QUIZ = 2

COST_FACULTY_CONNECT = 30  # coins per Faculty Connect search

# Coin packages (coins → som)
COIN_PACKAGE_PRICES: dict[CoinPackage, int] = {
    CoinPackage.PACK_10: 10_000,
    CoinPackage.PACK_50: 50_000,
    CoinPackage.PACK_100: 100_000,
}

# Package sizes (coins)
COIN_PACKAGE_SIZES: dict[CoinPackage, int] = {
    CoinPackage.PACK_10: 10,
    CoinPackage.PACK_50: 50,
    CoinPackage.PACK_100: 100,
}
COST_MATCH_ASSESSMENT = 30

COST_SCHOLARSHIP_MATCH = 20

COST_INTERVIEW_EVAL = 10

COST_EXTRACURRICULAR = 15
