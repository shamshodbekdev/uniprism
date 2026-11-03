"""
Interview question bank for admissions interviews.

Categories:
- intro: Tell me about yourself, etc.
- why_school: Why this university?
- academic: About your studies, interests
- extracurricular: Activities, leadership
- behavioral: STAR-method situations
- challenge: Difficulties, growth
"""

INTERVIEW_QUESTIONS: list[dict] = [
    # INTRO
    {"id": "intro-1", "category": "intro", "text": "Tell me about yourself."},
    {
        "id": "intro-2",
        "category": "intro",
        "text": "What are three words your friends would use to describe you?",
    },
    {
        "id": "intro-3",
        "category": "intro",
        "text": "What is something not on your application that you want us to know?",
    },
    {
        "id": "intro-4",
        "category": "intro",
        "text": "How would your teachers describe you in one sentence?",
    },
    {
        "id": "intro-5",
        "category": "intro",
        "text": "What do you do for fun when no one is watching?",
    },
    # WHY SCHOOL
    {"id": "why-1", "category": "why_school", "text": "Why are you interested in our university?"},
    {
        "id": "why-2",
        "category": "why_school",
        "text": "What specific program or professor at our school excites you?",
    },
    {
        "id": "why-3",
        "category": "why_school",
        "text": "How would you contribute to our campus community?",
    },
    {
        "id": "why-4",
        "category": "why_school",
        "text": "What do you hope to accomplish in your first year here?",
    },
    {
        "id": "why-5",
        "category": "why_school",
        "text": "If you could change one thing about our university, what would it be?",
    },
    # ACADEMIC
    {"id": "acad-1", "category": "academic", "text": "What is your favorite subject and why?"},
    {
        "id": "acad-2",
        "category": "academic",
        "text": "Describe a project or research you are proud of.",
    },
    {
        "id": "acad-3",
        "category": "academic",
        "text": "What book has influenced your thinking the most?",
    },
    {
        "id": "acad-4",
        "category": "academic",
        "text": "How do you approach a topic you find difficult?",
    },
    {
        "id": "acad-5",
        "category": "academic",
        "text": "What would you study if grades did not matter?",
    },
    # EXTRACURRICULAR
    {
        "id": "ec-1",
        "category": "extracurricular",
        "text": "What is your most meaningful extracurricular and why?",
    },
    {"id": "ec-2", "category": "extracurricular", "text": "Describe a time you led a team."},
    {
        "id": "ec-3",
        "category": "extracurricular",
        "text": "What impact have you had on your community?",
    },
    {
        "id": "ec-4",
        "category": "extracurricular",
        "text": "How do you balance academics with activities?",
    },
    {
        "id": "ec-5",
        "category": "extracurricular",
        "text": "What activity would you start at our school?",
    },
    # BEHAVIORAL (STAR)
    {
        "id": "beh-1",
        "category": "behavioral",
        "text": "Tell me about a time you failed. What did you learn?",
    },
    {"id": "beh-2", "category": "behavioral", "text": "Describe a conflict you resolved."},
    {
        "id": "beh-3",
        "category": "behavioral",
        "text": "Tell me about a time you had to ask for help.",
    },
    {
        "id": "beh-4",
        "category": "behavioral",
        "text": "Describe a moment when you changed your mind about something important.",
    },
    {
        "id": "beh-5",
        "category": "behavioral",
        "text": "Tell me about a time you worked with someone very different from you.",
    },
    # CHALLENGE
    {
        "id": "ch-1",
        "category": "challenge",
        "text": "What is the biggest challenge you have overcome?",
    },
    {"id": "ch-2", "category": "challenge", "text": "How do you handle stress or pressure?"},
    {
        "id": "ch-3",
        "category": "challenge",
        "text": "Describe a time you stood up for something you believed in.",
    },
    {
        "id": "ch-4",
        "category": "challenge",
        "text": "What is something you are currently struggling with?",
    },
    {"id": "ch-5", "category": "challenge", "text": "How have you grown in the last year?"},
]


def get_questions_by_category(category: str, limit: int = 5) -> list[dict]:
    """Return questions filtered by category."""
    if category == "any":
        return INTERVIEW_QUESTIONS[:limit]
    return [q for q in INTERVIEW_QUESTIONS if q["category"] == category][:limit]


def get_all_question_ids() -> set[str]:
    """Return all question IDs (for validation)."""
    return {q["id"] for q in INTERVIEW_QUESTIONS}


def get_question_by_id(qid: str) -> dict | None:
    """Look up a question by ID."""
    for q in INTERVIEW_QUESTIONS:
        if q["id"] == qid:
            return q
    return None
