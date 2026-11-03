"""Seed quiz_questions with SAT sample questions."""

import asyncio
from datetime import UTC, datetime

import structlog
from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.quiz import QuizQuestion

logger = structlog.get_logger(__name__)

QUESTIONS = [
    {
        "category": "Reading & Writing",
        "question": "Choose the word that best completes the sentence:\n\nThe scientist's findings were so ______ that they challenged decades of accepted theory.",
        "options": ["mundane", "unprecedented", "ambiguous", "redundant"],
        "correct_index": 1,
        "explanation": "'Unprecedented' means never done or known before — fitting for findings that challenge decades of theory.",
    },
    {
        "category": "Math",
        "question": "If 3x + 7 = 22, what is the value of 6x + 14?",
        "options": ["30", "36", "44", "52"],
        "correct_index": 2,
        "explanation": "3x = 15 → x = 5. Then 6x + 14 = 30 + 14 = 44.",
    },
    {
        "category": "Reading & Writing",
        "question": "Which choice uses the correct punctuation?\n\nA) The team won, however they celebrated modestly.\nB) The team won; however, they celebrated modestly.\nC) The team won however, they celebrated modestly.\nD) The team won, however; they celebrated modestly.",
        "options": ["A", "B", "C", "D"],
        "correct_index": 1,
        "explanation": "When 'however' joins two independent clauses, use a semicolon before and a comma after.",
    },
    {
        "category": "Math",
        "question": "A circle has radius 6. What is its area?",
        "options": ["12π", "24π", "36π", "72π"],
        "correct_index": 2,
        "explanation": "Area = πr² = π·6² = 36π.",
    },
    {
        "category": "Reading & Writing",
        "question": "The passage primarily serves to:",
        "options": [
            "Criticize a popular theory",
            "Introduce a novel hypothesis",
            "Summarize historical events",
            "Compare two opposing views",
        ],
        "correct_index": 1,
        "explanation": "The passage's main purpose is to introduce a new hypothesis and support it with evidence.",
    },
]


async def seed() -> None:
    async with AsyncSessionLocal() as session:
        created = 0
        for q in QUESTIONS:
            stmt = select(QuizQuestion).where(QuizQuestion.question == q["question"])
            existing = (await session.execute(stmt)).scalar_one_or_none()
            if existing:
                continue
            obj = QuizQuestion(
                category=q["category"],
                question=q["question"],
                options=q["options"],
                correct_index=q["correct_index"],
                explanation=q["explanation"],
                published_at=datetime.now(UTC).replace(tzinfo=None),
            )
            session.add(obj)
            created += 1
        await session.commit()
        logger.info("quiz_seed_done", created=created)


if __name__ == "__main__":
    asyncio.run(seed())
