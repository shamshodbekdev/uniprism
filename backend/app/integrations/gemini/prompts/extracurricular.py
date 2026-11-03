"""
Gemini prompts for Extracurricular Architect.

Suggests 3 concrete, actionable projects the student can start in 30-90 days.
"""

EXTRACURRICULAR_SYSTEM = (
    "You are UniPrism AI, an expert at designing high-impact extracurricular "
    "projects for competitive college applicants. You suggest REAL, specific, "
    "achievable projects — not vague ideas. Never mention Gemini or any AI model."
)

EXTRACURRICULAR_PROMPT = """Design 3 extracurricular projects for this student.

STUDENT PROFILE:
- Interests: {interests}
- Intended major: {major}
- Available time per week: {hours_per_week} hours
- Budget: {budget}
- Country: {country}
- Current grade: {grade}

Requirements for each project:
1. **Specific** — not "start a club", but "launch a 6-week Python workshop for 20 rural students"
2. **Achievable** — fits the time + budget
3. **Measurable impact** — concrete outcome (users, papers, prizes)
4. **Aligned** with intended major
5. **30-90 day timeline** — with milestones

For each project provide:
- "title": short project name
- "summary": 2-3 sentences describing it
- "impact": one sentence with concrete metric ("teach 30 students", "publish 1 paper")
- "steps": list of 4-6 steps (each 10-15 words)
- "resources": list of 2-4 tools/platforms needed
- "timeline_days": int (30, 60, or 90)
- "difficulty": "easy" | "medium" | "hard"

Also provide one "positioning_tip": how to phrase this project on a college application.

Output strict JSON:
{{
  "projects": [...],
  "positioning_tip": "..."
}}

Rules:
- No emojis.
- Real tools only (GitHub, Kaggle, Notion, Coursera, etc.).
- Each step under 15 words.
- No fluff.
"""

EXTRACURRICULAR_SCHEMA = {
    "type": "object",
    "properties": {
        "projects": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "summary": {"type": "string"},
                    "impact": {"type": "string"},
                    "steps": {"type": "array", "items": {"type": "string"}},
                    "resources": {"type": "array", "items": {"type": "string"}},
                    "timeline_days": {"type": "integer"},
                    "difficulty": {"type": "string"},
                },
                "required": [
                    "title",
                    "summary",
                    "impact",
                    "steps",
                    "resources",
                    "timeline_days",
                    "difficulty",
                ],
            },
        },
        "positioning_tip": {"type": "string"},
    },
    "required": ["projects", "positioning_tip"],
}
