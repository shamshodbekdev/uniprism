"""
API v1 router — aggregates all endpoint modules.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    chat,
    dev,
    essay,
    extracurricular,
    faculty,
    health,
    interview,
    leads,
    live_chat,
    match,
    payment,
    quiz,
    referral,
    sample_essays,
    scholarship,
    social,
    upload,
    users,
    vip,
    wallet,
)

api_router = APIRouter()

api_router.include_router(health.router, prefix="/health", tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(wallet.router, prefix="/wallet", tags=["Wallet"])
api_router.include_router(vip.router, prefix="/vip", tags=["VIP"])
api_router.include_router(referral.router, prefix="/referral", tags=["Referral"])
api_router.include_router(leads.router, prefix="/leads", tags=["Leads"])
api_router.include_router(quiz.router, prefix="/quiz", tags=["Quiz"])
api_router.include_router(faculty.router, prefix="/faculty", tags=["Faculty"])
api_router.include_router(essay.router, prefix="/essay", tags=["Essay"])
api_router.include_router(match.router, prefix="/match", tags=["Match"])
api_router.include_router(chat.router, prefix="/chat", tags=["Chat"])
api_router.include_router(scholarship.router, prefix="/scholarship", tags=["Scholarship"])
api_router.include_router(interview.router, prefix="/interview", tags=["Interview"])
api_router.include_router(dev.router, prefix="/auth", tags=["DEV"])
api_router.include_router(upload.router, prefix="/upload", tags=["Upload"])
api_router.include_router(payment.router, prefix="/payment", tags=["Payment"])
api_router.include_router(live_chat.router, prefix="/live-chat", tags=["Study Together"])
api_router.include_router(social.router, prefix="/social", tags=["Social"])
api_router.include_router(sample_essays.router)
api_router.include_router(
    extracurricular.router, prefix="/extracurricular", tags=["Extracurricular"]
)
