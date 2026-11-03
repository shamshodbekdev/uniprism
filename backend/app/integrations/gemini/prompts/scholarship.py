"""
Gemini prompts for Scholarship Matcher.

Given a student profile + a list of scholarships, Gemini ranks the top matches
and explains why each fits (or doesn't).
"""

SCHOLARSHIP_SYSTEM = (
    "You are UniPrism AI, an expert scholarship advisor. "
    "You match students to scholarships honestly based on eligibility. "
    "Never invent scholarships. Never mention Gemini or any AI model."
)

SCHOLARSHIP_MATCH_PROMPT = """A student wants to find the best scholarships for their profile.

STUDENT PROFILE:
- Country: {country}
- Degree level: {level}
- GPA: {gpa} (on 4.0 scale)
- IELTS: {ielts}
- SAT total: {sat_total}
- Field of study: {field}

CANDIDATE SCHOLARSHIPS (from our database):
{scholarships_json}

For EACH scholarship, decide:
1. "eligible": true if the student meets min_gpa, min_ielts, min_sat, and level. Otherwise false.
2. "match_score": int 0-100. Higher = better fit. Consider eligibility + field alignment + amount + prestige.
3. "reason": one sentence (max 20 words) explaining the score.

Output strict JSON:
{{
  "matches": [
    {{"id": "<scholarship id>", "eligible": true, "match_score": 95, "reason": "..."}}
  ]
}}

Rules:
- Only include scholarships the student is eligible for OR very close to eligible (score >= 30).
- Sort by match_score descending.
- Max 10 matches.
- Never invent scholarships not in the candidate list.
- No emojis.
"""

SCHOLARSHIP_MATCH_SCHEMA = {
    "type": "object",
    "properties": {
        "matches": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "eligible": {"type": "boolean"},
                    "match_score": {"type": "integer"},
                    "reason": {"type": "string"},
                },
                "required": ["id", "eligible", "match_score", "reason"],
            },
        }
    },
    "required": ["matches"],
}
