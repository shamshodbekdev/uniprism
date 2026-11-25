"""
UniSpeak scoring: turns a finished live session into a scored report.

The candidate's microphone audio (speech only, silences dropped) and the
transcript go to Gemini with a rubric for the session's mode; the model
scores each criterion and the overall result (IELTS band, CEFR level, visa
approval chance, ...) is computed here, so the maths is always consistent.

Normalised result, stored in speaking_sessions.evaluation:
{
  "mode": "ielts",
  "headline": {"value": 6.5, "max": 9, "label": "6.5", "caption": "Competent user"},
  "summary": str,
  "summary_uz": str,                  # the same wrap-up in Uzbek
  "learned": [str],                   # Daily Talk: words/phrases/rules taught
  "criteria": [{"key", "name", "score", "max", "feedback"}],
  "strengths": [str], "improvements": [str],
  "corrections": [{"original", "better", "note"}],
  "estimated_cefr": "B2" | None,
  "verdict": str | None, "reasons_for": [str], "reasons_against": [str],   # visa
  "audio_used": bool
}
"""

import array
import asyncio
import io
import math
import sys
import wave
from dataclasses import dataclass
from typing import Any

import structlog
from google.genai import types

from app.integrations.gemini import get_gemini_client
from app.integrations.gemini.prompts.unispeak import EMOTIONS, Scenario

logger = structlog.get_logger(__name__)

# Best quality-for-speed first; a busy model is skipped at once (generate_json_quick).
# gemini-3.7/3.8-flash were left out: they 503 or time out too often for an on-screen wait.
# gemini-3.5-flash moved last on 2026-11-23: it returns 429 (quota exhausted) for our key.
SCORING_MODELS = [
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash",
]
EMOTION_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
SCORING_TIMEOUT_SECONDS = 12  # per model attempt; a slow model falls through to the next
SCORING_DEADLINE_SECONDS = 90  # whole job, including retry rounds when Gemini is overloaded
SCORING_RETRY_PAUSE_SECONDS = 4
SCORING_THINKING_BUDGET = 1024
EMOTION_TIMEOUT_SECONDS = 4

MIN_WORDS_TO_SCORE = 25  # the candidate must actually have spoken
MAX_TRANSCRIPT_CHARS = 24_000

SAMPLE_RATE = 16_000
# Gemini inline data is capped at 20 MB (base64 adds a third): keep <= ~5 min of speech.
MAX_SPEECH_BYTES = 9_600_000
SPEECH_RMS_THRESHOLD = 350  # PCM16 RMS; quiet room ~50, speech ~1000-6000
SPEECH_HANGOVER_CHUNKS = 4  # keep ~400 ms after speech so words aren't clipped


class ScoringError(Exception):
    """The session could not be scored (too short, or the AI failed)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason  # "too_short" | "failed"


# ---------------------------------------------------------------- audio


class SpeechRecorder:
    """Keeps the candidate's speech from the live mic stream for scoring.

    A tiny energy-based voice activity detector drops silence (and the gaps
    while the AI talks), so a 14-minute test fits Gemini's inline size limit.
    """

    def __init__(self, max_bytes: int = MAX_SPEECH_BYTES) -> None:
        self._max_bytes = max_bytes
        self._chunks: list[bytes] = []
        self._size = 0
        self._hangover = 0
        self._previous: bytes | None = None  # one chunk of pre-roll

    @staticmethod
    def rms(chunk: bytes) -> float:
        samples = array.array("h")
        samples.frombytes(chunk[: len(chunk) - len(chunk) % 2])
        if sys.byteorder == "big":
            samples.byteswap()
        if not samples:
            return 0.0
        return math.sqrt(sum(s * s for s in samples) / len(samples))

    def add(self, chunk: bytes) -> bool:
        """Keep the chunk if it is speech. Returns True when it is voiced."""
        if not chunk:
            return False
        voiced = self.rms(chunk) >= SPEECH_RMS_THRESHOLD
        if self._size >= self._max_bytes:
            return voiced
        if voiced:
            if self._hangover == 0 and self._previous is not None:
                self._keep(self._previous)
            self._hangover = SPEECH_HANGOVER_CHUNKS
            self._keep(chunk)
        elif self._hangover > 0:
            self._hangover -= 1
            self._keep(chunk)
        self._previous = chunk
        return voiced

    def _keep(self, chunk: bytes) -> None:
        room = self._max_bytes - self._size
        if room > 0:
            piece = chunk[:room]
            self._chunks.append(piece)
            self._size += len(piece)

    @property
    def seconds(self) -> float:
        return self._size / (SAMPLE_RATE * 2)

    def wav(self) -> bytes | None:
        """16 kHz mono WAV of the kept speech, or None if under a second."""
        if self.seconds < 1:
            return None
        buf = io.BytesIO()
        with wave.open(buf, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(SAMPLE_RATE)
            out.writeframes(b"".join(self._chunks))
        return buf.getvalue()


# ---------------------------------------------------------------- rubrics


@dataclass(frozen=True)
class Criterion:
    key: str
    name: str
    guide: str  # what the model looks for
    max_score: int | None = None  # overrides the rubric's max (CEFR parts differ)


@dataclass(frozen=True)
class Rubric:
    max_score: int
    criteria: tuple[Criterion, ...]
    instructions: str

    def top(self, criterion: Criterion) -> int:
        return criterion.max_score or self.max_score


_IELTS = Rubric(
    9,
    (
        Criterion(
            "fluency_coherence",
            "Fluency & Coherence",
            "speaking at length without noticeable effort, hesitation, self-correction and "
            "repetition; logical sequencing and a range of linking words",
        ),
        Criterion(
            "lexical_resource",
            "Lexical Resource",
            "range and precision of vocabulary, less common and idiomatic items, collocation, "
            "and the ability to paraphrase",
        ),
        Criterion(
            "grammatical_range",
            "Grammatical Range & Accuracy",
            "variety of simple and complex structures and how often sentences are error-free",
        ),
        Criterion(
            "pronunciation",
            "Pronunciation",
            "intelligibility, individual sounds, word and sentence stress, intonation, rhythm "
            "and connected speech, and the effect of the accent on the listener",
        ),
    ),
    """Assess like a trained IELTS Speaking examiner using the public IELTS Speaking
band descriptors. Give each criterion a whole band from 0 to 9. Calibration:
- Band 9: fully fluent and coherent, precise idiomatic vocabulary, consistently
  accurate complex grammar, effortless to understand.
- Band 7: speaks at length with only occasional hesitation, flexible vocabulary
  with some less common items, frequent error-free complex sentences, easy to
  understand despite some L1 features.
- Band 5: keeps going but relies on repetition, self-correction and slow
  speech; limited vocabulary and simple linking; basic sentences mostly
  accurate, complex ones contain errors; pronunciation sometimes unclear.
- Band 3: long pauses, simple memorised phrases, very limited vocabulary and
  grammar, often hard to understand.
Be a strict, realistic examiner: do not inflate. Short or one-word answers
cannot reach Band 6+ in Fluency & Coherence.""",
)

# CEFR multilevel: like the national exam, each part gets a raw score (Parts
# 1.1, 1.2 and 2 out of 5, Part 3 out of 6, 21 in all) that is converted to the
# 0-75 scale. Every part is judged on grammar, vocabulary, fluency and
# coherence; the raw points describe the CEFR level shown in that part, so a
# candidate at one level throughout lands in that level's 75-point band.
_CEFR_ASPECTS = (
    "grammatical range and accuracy, vocabulary range and precision, fluency, and "
    "coherence and cohesion"
)
_CEFR = Rubric(
    5,
    (
        Criterion(
            "part1_1",
            "Part 1.1 · Personal questions",
            "the three short personal answers: relevant, extended answers with reasons; "
            + _CEFR_ASPECTS,
            5,
        ),
        Criterion(
            "part1_2",
            "Part 1.2 · Picture comparison",
            "describing and comparing both pictures, then answering the two questions with "
            "reasons and examples; " + _CEFR_ASPECTS,
            5,
        ),
        Criterion(
            "part2",
            "Part 2 · Long turn",
            "a sustained, well-organised two-minute talk that covers every question on the "
            "card with detail and examples; " + _CEFR_ASPECTS,
            5,
        ),
        Criterion(
            "part3",
            "Part 3 · Argument",
            "a balanced two-minute argument using points for and against the statement, "
            "developed with reasons and examples, ending in a clear opinion; " + _CEFR_ASPECTS,
            6,
        ),
    ),
    """Assess like an examiner for the national CEFR multilevel speaking test.
Score each PART of the test separately, from what the candidate said in that
part only (the EXAMINER's lines say which part is running: Part 1.1, Part
1.2, Part 2, Part 3). In every part judge the same four aspects: grammatical
range and accuracy, vocabulary, fluency, and coherence and cohesion.
Pronunciation only counts where it makes the candidate hard to understand.

Parts 1.1, 1.2 and 2 are scored 0-5:
- 5 = C1: fluent and spontaneous, wide precise vocabulary, complex structures
  used accurately, well-organised, fully developed answers.
- 4 = B2: clear and detailed, can give reasons and examples, some complex
  sentences, occasional errors that do not block understanding.
- 3 = B1: keeps going on familiar topics with some pauses, simple linking
  (and, but, because), mostly simple sentences, noticeable errors.
- 2 = A2: short simple phrases and sentences, basic vocabulary, frequent
  pauses and errors, answers barely developed.
- 1 = A1: isolated words or memorised phrases.
- 0 = no answer, nothing rateable, off-topic, or answered only in Uzbek.
Part 3 is scored 0-6: 6 = C1, 5 = strong B2 (close to C1), 4 = B2, 3 = B1,
2 = A2, 1 = A1, 0 = no answer.

Task completion caps the score: an answer that is much too short for its time
(a few words for a 30-second answer, under a minute in Part 2 or 3), ignores
the question, describes only one picture, or argues only one side of the
statement cannot get the top score of that part. A part the candidate never
reached (the test ended early) scores 0. Be a strict, realistic examiner: do
not inflate.""",
)

_DAILY = Rubric(
    10,
    (
        Criterion("fluency", "Fluency", "keeping the conversation going with natural pace"),
        Criterion("vocabulary", "Vocabulary", "range and natural, everyday word choice"),
        Criterion("grammar", "Grammar", "accuracy and variety of sentences"),
        Criterion("pronunciation", "Pronunciation", "clarity, stress and intonation"),
        Criterion(
            "interaction",
            "Conversation skills",
            "answering naturally, asking questions back, reacting to the other person's mood",
        ),
    ),
    """This was a casual conversation practice with an emotional character, not an
exam. Score each criterion 0-10 (10 = like a fluent proficient speaker) and
estimate the learner's overall CEFR level. Be encouraging in tone but honest
in the numbers. Also comment on how well they handled the character's mood.""",
)

_VISA = Rubric(
    10,
    (
        Criterion(
            "purpose", "Clear purpose", "a clear, consistent and genuine reason for studying"
        ),
        Criterion(
            "course_knowledge",
            "Course & university knowledge",
            "specific details about the program, university and why it fits them",
        ),
        Criterion(
            "finances",
            "Financial credibility",
            "who pays, how much, and how convincingly the funds were explained",
        ),
        Criterion(
            "home_ties",
            "Ties & future plans",
            "credible plans after study and ties to the home country",
        ),
        Criterion(
            "communication",
            "Confidence & consistency",
            "answering directly, confidently and without contradictions or memorised speeches",
        ),
    ),
    """Assess like an experienced visa officer for {country}. Score each criterion
0-10 and estimate the percentage chance that an officer would approve the visa
based only on this interview (5-95). Remember officers refuse when the purpose
is unclear, the answers sound memorised or inconsistent, funding is vague, or
return intentions are weak. List concrete reasons for and against approval,
quoting what the applicant said. Assume documents are in order unless the
applicant revealed a problem.""",
)

_ADMISSIONS = Rubric(
    10,
    (
        Criterion("content", "Content", "specific, relevant answers with real examples"),
        Criterion("structure", "Structure", "clear, logical answers (for example STAR)"),
        Criterion("authenticity", "Authenticity", "genuine and personal, not rehearsed clichés"),
        Criterion("impact", "Impact", "memorable insight, growth and fit with the university"),
        Criterion("communication", "Spoken English", "fluency, clarity and vocabulary"),
    ),
    """Assess like a university admissions interviewer at {university}, for an
applicant to {major}. Score each criterion 0-10.""",
)

AI_LABELS = {
    "ielts": "EXAMINER",
    "cefr": "EXAMINER",
    "daily": "PARTNER",
    "visa": "OFFICER",
    "admissions": "INTERVIEWER",
}

RUBRICS: dict[str, Rubric] = {
    "ielts": _IELTS,
    "cefr": _CEFR,
    "daily": _DAILY,
    "visa": _VISA,
    "admissions": _ADMISSIONS,
}

CEFR_LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
# National CEFR multilevel scale: 0-75 points, highest level C1.
CEFR_POINT_BANDS = (("C1", 65), ("B2", 51), ("B1", 38), ("A2", 20), ("A1", 0))
CEFR_MAX_POINTS = 75
CEFR_RAW_MAX = 21  # 5 + 5 + 5 + 6 raw points over the four parts


def cefr_points(raw_total: int) -> int:
    """Raw part scores (0-21) on the 0-75 scale, linearly."""
    return round(max(0, min(CEFR_RAW_MAX, raw_total)) * CEFR_MAX_POINTS / CEFR_RAW_MAX)


IELTS_BAND_NAMES = {
    9: "Expert user",
    8: "Very good user",
    7: "Good user",
    6: "Competent user",
    5: "Modest user",
    4: "Limited user",
    3: "Extremely limited user",
    2: "Intermittent user",
    1: "Non-user",
    0: "Did not attempt",
}


def ielts_overall(bands: list[int]) -> float:
    """Average of the four criteria, rounded the IELTS way.

    .25 rounds up to the next half band and .75 up to the next whole band.
    """
    mean = sum(bands) / len(bands)
    whole = math.floor(mean)
    frac = mean - whole
    if frac >= 0.75:
        return float(whole + 1)
    if frac >= 0.25:
        return whole + 0.5
    return float(whole)


def cefr_level_for_points(points: int) -> str:
    for level, minimum in CEFR_POINT_BANDS:
        if points >= minimum:
            return level
    return "A1"


def cefr_for_ielts(band: float) -> str:
    if band >= 8.5:
        return "C2"
    if band >= 7:
        return "C1"
    if band >= 5.5:
        return "B2"
    if band >= 4:
        return "B1"
    if band >= 3:
        return "A2"
    return "A1"


def visa_verdict(chance: int) -> str:
    if chance >= 70:
        return "Likely approved"
    if chance >= 45:
        return "Borderline"
    return "High risk of refusal"


# ---------------------------------------------------------------- prompt


SCORING_SYSTEM = (
    "You are UniSpeak's expert speaking assessor. You give honest, specific, "
    "actionable feedback in clear English, addressed to the student as 'you', and "
    "you quote their actual words as evidence. Never mention AI models or the "
    "technology used."
)


def _schema(rubric: Rubric, mode: str) -> dict[str, Any]:
    text = {"type": "string"}
    texts = {"type": "array", "items": text}
    criteria = {
        c.key: {
            "type": "object",
            "properties": {"score": {"type": "integer"}, "feedback": text},
            "required": ["score", "feedback"],
        }
        for c in rubric.criteria
    }
    props: dict[str, Any] = {
        "summary": text,
        "summary_uz": text,
        "criteria": {
            "type": "object",
            "properties": criteria,
            "required": [c.key for c in rubric.criteria],
        },
        "strengths": texts,
        "improvements": texts,
        "corrections": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"original": text, "better": text, "note": text},
                "required": ["original", "better", "note"],
            },
        },
    }
    required = list(props)
    if mode == "daily":
        props["estimated_cefr"] = {"type": "string", "enum": list(CEFR_LEVELS)}
        props["learned"] = texts
        required += ["estimated_cefr", "learned"]
    if mode == "visa":
        props["approval_chance"] = {"type": "integer"}
        props["reasons_for"] = texts
        props["reasons_against"] = texts
        required += ["approval_chance", "reasons_for", "reasons_against"]
    return {"type": "object", "properties": props, "required": required}


def format_transcript(turns: list[dict[str, str]], ai_label: str) -> str:
    lines = [
        f"{ai_label if t['role'] == 'model' else 'CANDIDATE'}: {t['text']}"
        for t in turns
        if t.get("text")
    ]
    text = "\n".join(lines)
    if len(text) > MAX_TRANSCRIPT_CHARS:
        text = "[...earlier part cut...]\n" + text[-MAX_TRANSCRIPT_CHARS:]
    return text


def build_scoring_prompt(
    scenario: Scenario,
    turns: list[dict[str, str]],
    *,
    has_audio: bool,
    university: str | None = None,
    major: str | None = None,
) -> str:
    rubric = RUBRICS[scenario.mode]
    instructions = rubric.instructions.format(
        country=scenario.country or "the destination country",
        university=university or "the university",
        major=major or "their intended major",
    )
    criteria = "\n".join(
        f"- {c.key} ({c.name}, 0-{rubric.top(c)}): {c.guide}" for c in rubric.criteria
    )
    ai_label = AI_LABELS[scenario.mode]
    if has_audio:
        audio_note = (
            "The attached audio is the candidate's own voice (silences removed; it may "
            "be cut after about five minutes). Use it for pronunciation, intonation, pace "
            "and hesitation."
        )
    else:
        audio_note = (
            "No audio is available. Estimate pronunciation conservatively from indirect "
            "evidence and say in its feedback that it was estimated without audio."
        )
    learned_rule = (
        "\n- learned: the 3-6 English words, phrases or grammar rules the PARTNER "
        "taught in this lesson, each as a short line like \"'I am going' = "
        "'Men ketyapman' (present continuous)\" (empty list if none)."
        if scenario.mode == "daily"
        else ""
    )
    return f"""Session: {scenario.title}

{instructions}

Score these criteria (whole numbers, range in brackets):
{criteria}

{audio_note}

The transcript below was made by automatic speech recognition, so the
candidate's words may contain recognition errors: do not penalise grammar or
vocabulary for obvious mis-hearings. Judge only the CANDIDATE's lines, never the
{ai_label}'s. If the candidate said very little, the scores must be low.

The {ai_label} may have helped in Uzbek, and the candidate may have answered
partly in Uzbek. Score only their English: Uzbek answers show the ideas but not
English ability, so they must lower the language scores. If they used Uzbek,
say so kindly in the summary and encourage them to try English next time.

Write every comment to the candidate in the second person ("you", "your"), never
by name or as "he"/"she".
- summary: 2-3 sentences on overall performance.
- summary_uz: the same summary in simple Uzbek (Latin alphabet), for students
  who are still beginners in English.{learned_rule}
- for each criterion: a score and 1-3 sentences of specific feedback.
- strengths: 2-4 points; improvements: 2-4 concrete, actionable points.
- corrections: up to 5 real mistakes or weak phrases the candidate said, each
  with a better version and a short note (empty list if none).

TRANSCRIPT:
{format_transcript(turns, ai_label)}
"""


# ---------------------------------------------------------------- scoring


def user_word_count(turns: list[dict[str, str]]) -> int:
    return sum(len(t["text"].split()) for t in turns if t.get("role") == "user")


def _clean_list(value: Any, limit: int = 6) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(v).strip() for v in value if str(v).strip()][:limit]


def normalise(mode: str, raw: dict[str, Any], *, audio_used: bool) -> dict[str, Any]:
    """Clamp model scores and compute the headline result for the mode."""
    rubric = RUBRICS[mode]
    raw_criteria = raw.get("criteria") if isinstance(raw.get("criteria"), dict) else {}
    criteria = []
    for c in rubric.criteria:
        item = raw_criteria.get(c.key) or {}
        try:
            score = int(item.get("score", 0))
        except (TypeError, ValueError):
            score = 0
        criteria.append(
            {
                "key": c.key,
                "name": c.name,
                "score": max(0, min(rubric.top(c), score)),
                "max": rubric.top(c),
                "feedback": str(item.get("feedback") or "").strip(),
            }
        )
    scores = [c["score"] for c in criteria]

    corrections = []
    for item in raw.get("corrections") or []:
        if isinstance(item, dict) and item.get("original") and item.get("better"):
            corrections.append(
                {
                    "original": str(item["original"]).strip(),
                    "better": str(item["better"]).strip(),
                    "note": str(item.get("note") or "").strip(),
                }
            )

    result: dict[str, Any] = {
        "mode": mode,
        "summary": str(raw.get("summary") or "").strip(),
        "summary_uz": str(raw.get("summary_uz") or "").strip(),
        "learned": _clean_list(raw.get("learned")) if mode == "daily" else [],
        "criteria": criteria,
        "strengths": _clean_list(raw.get("strengths")),
        "improvements": _clean_list(raw.get("improvements")),
        "corrections": corrections[:5],
        "estimated_cefr": None,
        "verdict": None,
        "reasons_for": [],
        "reasons_against": [],
        "audio_used": audio_used,
    }

    if mode == "ielts":
        band = ielts_overall(scores)
        result["headline"] = {
            "value": band,
            "max": 9,
            "label": f"{band:.1f}",
            "caption": IELTS_BAND_NAMES[int(band)],
        }
        result["estimated_cefr"] = cefr_for_ielts(band)
    elif mode == "cefr":
        points = cefr_points(sum(scores))
        level = cefr_level_for_points(points)
        result["headline"] = {
            "value": points,
            "max": CEFR_MAX_POINTS,
            "label": level,
            "caption": f"{points} / {CEFR_MAX_POINTS} points",
        }
        result["estimated_cefr"] = level
    elif mode == "visa":
        try:
            chance = int(raw.get("approval_chance", 0))
        except (TypeError, ValueError):
            chance = 0
        chance = max(5, min(95, chance))
        result["headline"] = {
            "value": chance,
            "max": 100,
            "label": f"{chance}%",
            "caption": visa_verdict(chance),
        }
        result["verdict"] = visa_verdict(chance)
        result["reasons_for"] = _clean_list(raw.get("reasons_for"))
        result["reasons_against"] = _clean_list(raw.get("reasons_against"))
    else:  # daily, admissions: 0-100
        score = round(sum(scores) / (len(scores) * rubric.max_score) * 100)
        caption = "Conversation score" if mode == "daily" else "Interview score"
        result["headline"] = {"value": score, "max": 100, "label": str(score), "caption": caption}
        if mode == "daily":
            level = raw.get("estimated_cefr")
            result["estimated_cefr"] = level if level in CEFR_LEVELS else None
    return result


async def score_session(
    scenario: Scenario,
    turns: list[dict[str, str]],
    *,
    audio_wav: bytes | None = None,
    university: str | None = None,
    major: str | None = None,
) -> dict[str, Any]:
    """Score one finished session. Raises ScoringError("too_short" | "failed")."""
    if user_word_count(turns) < MIN_WORDS_TO_SCORE:
        raise ScoringError("too_short")
    prompt = build_scoring_prompt(
        scenario, turns, has_audio=audio_wav is not None, university=university, major=major
    )
    contents: list[Any] = [prompt]
    if audio_wav is not None:
        contents.append(types.Part.from_bytes(data=audio_wav, mime_type="audio/wav"))
    schema = _schema(RUBRICS[scenario.mode], scenario.mode)
    loop = asyncio.get_running_loop()
    deadline = loop.time() + SCORING_DEADLINE_SECONDS
    attempt = 0
    while True:
        attempt += 1
        try:
            raw = await get_gemini_client().generate_json_quick(
                contents,
                schema,
                models=SCORING_MODELS,
                system_instruction=SCORING_SYSTEM,
                temperature=0.2,
                per_model_timeout=SCORING_TIMEOUT_SECONDS,
                thinking_budget=SCORING_THINKING_BUDGET,
                max_output_tokens=8192,
            )
            return normalise(scenario.mode, raw, audio_used=audio_wav is not None)
        except Exception as exc:
            remaining = deadline - loop.time()
            if remaining < SCORING_RETRY_PAUSE_SECONDS + 5:
                logger.error(
                    "unispeak_scoring_failed",
                    scenario=scenario.key,
                    attempts=attempt,
                    error=repr(exc)[:300],
                )
                raise ScoringError("failed") from exc
            logger.warning("unispeak_scoring_retry", scenario=scenario.key, attempt=attempt)
            await asyncio.sleep(SCORING_RETRY_PAUSE_SECONDS)


# ---------------------------------------------------------------- answers

TRANSCRIBE_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.6-flash"]
TRANSCRIBE_TIMEOUT_SECONDS = 15

_TRANSCRIBE_SCHEMA = {
    "type": "object",
    "properties": {"text": {"type": "string"}},
    "required": ["text"],
}

_TRANSCRIBE_PROMPT = """Transcribe this recording of a language learner answering an
exam question. Write exactly what they say, word for word, keeping their
grammar mistakes; do not correct or summarise. Leave out filler sounds like
"um". They may speak English or Uzbek: write Uzbek in the Latin alphabet.
If there is no clear speech, return an empty text."""


async def transcribe_answer(wav: bytes) -> str:
    """Words of one scripted answer (the examiner model does not hear those).
    Returns "" when nothing intelligible was said or transcription failed."""
    try:
        raw = await get_gemini_client().generate_json_quick(
            [_TRANSCRIBE_PROMPT, types.Part.from_bytes(data=wav, mime_type="audio/wav")],
            _TRANSCRIBE_SCHEMA,
            models=TRANSCRIBE_MODELS,
            temperature=0,
            per_model_timeout=TRANSCRIBE_TIMEOUT_SECONDS,
            max_output_tokens=2048,  # gemini-3.5-flash-lite rejects thinking_budget=0
        )
    except Exception as exc:
        logger.warning("unispeak_transcribe_failed", error=repr(exc)[:200])
        return ""
    return " ".join(str(raw.get("text") or "").split())


# ---------------------------------------------------------------- emotion

_EMOTION_SCHEMA = {
    "type": "object",
    "properties": {"emotion": {"type": "string", "enum": list(EMOTIONS)}},
    "required": ["emotion"],
}


async def classify_emotion(text: str, base: str) -> str | None:
    """Mood of one AI line, for the Daily Talk avatar. None on any failure."""
    text = " ".join(text.split())[-600:]
    if not text:
        return None
    prompt = (
        f"A character whose usual mood is '{base}' just said:\n\"{text}\"\n"
        "Which single emotion does this line express most strongly?"
    )
    try:
        raw = await asyncio.wait_for(
            get_gemini_client().generate_json_quick(
                prompt,
                _EMOTION_SCHEMA,
                models=EMOTION_MODELS,
                temperature=0,
                per_model_timeout=EMOTION_TIMEOUT_SECONDS,
                max_output_tokens=64,
            ),
            EMOTION_TIMEOUT_SECONDS * 2,
        )
    except Exception as exc:  # cosmetic feature: never break the call
        logger.info("unispeak_emotion_skipped", error=repr(exc)[:120])
        return None
    emotion = raw.get("emotion")
    return emotion if emotion in EMOTIONS else None
