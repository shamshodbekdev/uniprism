"""
Gemini prompts for Match Assessment (Profile Strength).

Evaluates a student profile across 6 dimensions and returns a 0-100 score
with category (Likely / Match / Reach / High Reach).
"""

MATCH_ASSESSMENT_SYSTEM = (
    "You are a senior college admissions consultant with 20 years of "
    "experience evaluating applicants for top-100 universities worldwide. "
    "You give honest, evidence-based assessments — never false hope."
)

MATCH_ASSESSMENT_PROMPT = """Evaluate this student profile for competitive university admissions.

PROFILE:
- Target university: {target_university}
- SAT total: {sat_total}
- SAT Math: {sat_math}
- SAT EBRW: {sat_ebrw}
- IELTS: {ielts}
- TOEFL: {toefl}
- GPA: {gpa} (on 4.0 scale)
- Extracurriculars: {extracurriculars}
- Intended major: {intended_major}
- Country of origin: {country}

Evaluate 6 dimensions (0-100 each):
1. **Academic rigor** — GPA, course load, AP/IB
2. **Test scores** — SAT/IELTS relative to target
3. **Extracurriculars** — depth, leadership, impact
4. **Awards/honors** — national/international recognition
5. **Research/innovation** — publications, projects, competitions
6. **Fit** — alignment with target university's profile

Overall score = weighted average (academic 30%, tests 25%, ECs 25%, awards 10%, research 5%, fit 5%).

Category rules:
- 85-100: Likely
- 70-84: Match
- 55-69: Reach
- 0-54: High Reach

Output strict JSON:
- "overall_score": int (0-100)
- "category": one of "Likely", "Match", "Reach", "High Reach"
- "dimensions": object with 6 keys (academic, tests, extracurriculars, awards, research, fit) — each 0-100
- "strengths": list[str] (2-4 concrete strengths)
- "gaps": list[str] (2-4 concrete weaknesses)
- "actionable_tips": list[str] (exactly 3 specific steps to improve)

Rules:
- Be honest. If scores are weak, say so.
- Compare to median admitted student at target university.
- No emojis. No fluff. Specific numbers when possible.
"""

MATCH_ASSESSMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "overall_score": {"type": "integer"},
        "category": {"type": "string"},
        "dimensions": {
            "type": "object",
            "properties": {
                "academic": {"type": "integer"},
                "tests": {"type": "integer"},
                "extracurriculars": {"type": "integer"},
                "awards": {"type": "integer"},
                "research": {"type": "integer"},
                "fit": {"type": "integer"},
            },
            "required": ["academic", "tests", "extracurriculars", "awards", "research", "fit"],
        },
        "strengths": {"type": "array", "items": {"type": "string"}},
        "gaps": {"type": "array", "items": {"type": "string"}},
        "actionable_tips": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "overall_score",
        "category",
        "dimensions",
        "strengths",
        "gaps",
        "actionable_tips",
    ],
}
