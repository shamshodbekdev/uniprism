"""
Gemini prompts for Essay Audit.

Analyzes a Common App essay across 4 dimensions and returns structured JSON.
"""

ESSAY_AUDIT_SYSTEM = (
    "You are an expert college admissions counselor with 15+ years of "
    "experience reading Common App essays for Ivy League universities. "
    "You give honest, specific, actionable feedback — never flattery."
)

ESSAY_AUDIT_PROMPT = """Analyze this Common App essay.

ESSAY:
{essay_text}

Evaluate on 4 dimensions (0-100 each):
1. **Hook** — Does the opening grab attention in the first 2 sentences?
2. **Show, Don't Tell** — Concrete details vs abstract claims?
3. **Cliché-free** — No overused phrases ("since childhood", "passion for", "I learned that")?
4. **Reflection** — Self-awareness + growth + insight about self?

Scoring guide:
- 90-100: Exceptional, Ivy League level
- 75-89: Strong, competitive
- 60-74: Average, needs work
- 0-59: Weak, major revision needed

Output strict JSON with EXACTLY these keys:
- "overall_score": int (0-100, weighted average)
- "hook_score": int
- "show_dont_tell_score": int
- "cliche_score": int
- "reflection_score": int
- "critical_flaws": list[str] (2-4 specific problems, concrete quotes)
- "actionable_tips": list[str] (exactly 3 tips, each actionable)
- "strengths": list[str] (2-4 genuine strengths)

Rules:
- Cite specific phrases from the essay when pointing out issues.
- Do NOT invent content not present.
- Keep each item under 25 words.
- No emojis, no markdown in values.
"""

# JSON schema for Gemini structured output
ESSAY_AUDIT_SCHEMA = {
    "type": "object",
    "properties": {
        "overall_score": {"type": "integer"},
        "hook_score": {"type": "integer"},
        "show_dont_tell_score": {"type": "integer"},
        "cliche_score": {"type": "integer"},
        "reflection_score": {"type": "integer"},
        "critical_flaws": {"type": "array", "items": {"type": "string"}},
        "actionable_tips": {"type": "array", "items": {"type": "string"}},
        "strengths": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "overall_score",
        "hook_score",
        "show_dont_tell_score",
        "cliche_score",
        "reflection_score",
        "critical_flaws",
        "actionable_tips",
        "strengths",
    ],
}
