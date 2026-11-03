"""
Gemini prompts for Faculty Connect.

Two tasks:
1. Analyze a professor's recent paper (3 bullet summary).
2. Draft a personalized cold email (subject + 3 paragraphs).
"""

PAPER_ANALYSIS_PROMPT = """You are an academic research assistant.

Analyze this research paper and produce a concise summary for a
motivated high-school student who wants to offer remote help.

Paper title: {title}
Publication year: {year}
Abstract:
{abstract}

Output strict JSON with exactly these keys:
- "key_finding": What did the authors discover? 1-2 sentences, no jargon.
- "current_challenge": What problem is the lab still trying to solve? 1-2 sentences.
- "student_role": How could a motivated student with skills in {student_skills} help? 1-2 sentences, concrete.

Do NOT include any other keys. Keep each value under 40 words.
"""


COLD_EMAIL_PROMPT = """You are an expert at writing cold emails to professors.

Write a short, professional, personalized cold email from a motivated
high-school student to a professor. The email must NOT look like a template.

Context:
- Student name: {student_name}
- Student skills: {student_skills}
- Professor name: {professor_name}
- Professor institution: {institution}
- Paper title: {paper_title}
- Paper key finding: {key_finding}
- Paper current challenge: {current_challenge}
- Student's potential role: {student_role}

Requirements:
1. Subject line: specific, mentions the paper title (shortened if needed).
   Example: "Inquiry regarding [Paper Title] & remote research help"
2. Body: exactly 3 short paragraphs.
   - Paragraph 1: Introduce yourself + show you READ the paper
     (mention one specific idea from it). No flattery.
   - Paragraph 2: Show your skills + offer SPECIFIC remote help
     (free, 5-10 hours/week). Mention concrete tools.
   - Paragraph 3: Request a short 15-minute Zoom call, or ask if
     they have a small remote task you can try.
3. Tone: respectful, direct, no buzzwords, no AI-sounding phrases.
4. Do NOT use phrases like "I hope this email finds you well".
5. End with: "Best regards, {student_name}"
6. Keep body under 200 words.

Output strict JSON with exactly these keys:
- "subject": the subject line
- "body": the full email body (with \\n\\n between paragraphs)
- "word_count": integer word count of the body
"""
