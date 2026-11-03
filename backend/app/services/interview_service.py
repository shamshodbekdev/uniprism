"""Interview Simulator service."""

import asyncio
from pathlib import Path

import structlog

from app.data.interview_questions import get_question_by_id, get_questions_by_category
from app.integrations.gemini import get_gemini_client
from app.integrations.gemini.prompts.interview import (
    INTERVIEW_ANSWER_PROMPT,
    INTERVIEW_ANSWER_SCHEMA,
    INTERVIEW_SYSTEM,
)
from app.schemas.interview import InterviewEvaluateRequest

logger = structlog.get_logger(__name__)


class InterviewServiceError(Exception):
    pass


class InterviewService:
    def __init__(self) -> None:
        self._gemini = get_gemini_client()

    def list_questions(self, category: str = "any", limit: int = 5) -> list[dict]:
        return get_questions_by_category(category, limit)

    async def generate_questions(self, university: str, major: str) -> list[str]:
        prompt = (
            f"Generate exactly 5 DIFFERENT interview questions for a student applying to "
            f"{university} for {major}. Do not repeat questions. Mix of intro, why-school, "
            f'behavioral, extracurricular, and challenge. Output JSON: {{"questions": ["..."]}}'
        )
        try:
            result = await self._gemini.generate_json(
                prompt=prompt,
                schema={
                    "type": "object",
                    "properties": {"questions": {"type": "array", "items": {"type": "string"}}},
                    "required": ["questions"],
                },
                system_instruction="You are a professional university interviewer.",
                temperature=0.9,
            )
            return result.get("questions", [])[:5]
        except Exception as exc:
            logger.error("interview_generate_failed", error=str(exc))
            raise InterviewServiceError("AI could not generate questions.") from exc

    async def evaluate_full_interview(self, questions: list[str], answers: list[str]) -> dict:
        qa_pairs = "\n\n".join(
            [
                f"Q{i + 1}: {q}\nA{i + 1}: {a}"
                for i, (q, a) in enumerate(zip(questions, answers, strict=False))
            ]
        )
        prompt = (
            f"Evaluate this interview. Questions and Answers:\n\n{qa_pairs}\n\n"
            f'Output strict JSON: {{"overall_score": int, "dimensions": {{"content": int, "structure": int, "authenticity": int, "impact": int}}, "strengths": ["..."], "improvements": ["..."], "rewrite_suggestion": "..."}}'
        )
        try:
            return await self._gemini.generate_json(
                prompt=prompt,
                schema={
                    "type": "object",
                    "properties": {
                        "overall_score": {"type": "integer"},
                        "dimensions": {
                            "type": "object",
                            "properties": {
                                "content": {"type": "integer"},
                                "structure": {"type": "integer"},
                                "authenticity": {"type": "integer"},
                                "impact": {"type": "integer"},
                            },
                            "required": ["content", "structure", "authenticity", "impact"],
                        },
                        "strengths": {"type": "array", "items": {"type": "string"}},
                        "improvements": {"type": "array", "items": {"type": "string"}},
                        "rewrite_suggestion": {"type": "string"},
                    },
                    "required": [
                        "overall_score",
                        "dimensions",
                        "strengths",
                        "improvements",
                        "rewrite_suggestion",
                    ],
                },
                system_instruction="You are a professional university interviewer.",
                temperature=0.3,
            )
        except Exception as exc:
            logger.error("interview_full_eval_failed", error=str(exc))
            raise InterviewServiceError("AI evaluation failed.") from exc

    async def transcribe_audio(self, file_path: str) -> str:
        from google.genai import types

        try:
            with await asyncio.to_thread(Path(file_path).read_bytes) as f:
                audio_bytes = f

            response = await self._gemini._client.aio.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=[
                    "Transcribe this audio exactly as spoken. Only output the transcribed text, nothing else.",
                    types.Part.from_bytes(data=audio_bytes, mime_type="audio/webm"),
                ],
            )
            return response.text.strip()
        except Exception as exc:
            logger.error("transcribe_failed", error=str(exc))
            raise InterviewServiceError("Could not transcribe audio.") from exc

    async def evaluate(self, request: InterviewEvaluateRequest) -> dict:
        question = get_question_by_id(request.question_id)
        if question is None:
            raise InterviewServiceError(f"Question '{request.question_id}' not found.")
        prompt = INTERVIEW_ANSWER_PROMPT.format(question=question["text"], answer=request.answer)
        try:
            result = await self._gemini.generate_json(
                prompt=prompt,
                schema=INTERVIEW_ANSWER_SCHEMA,
                system_instruction=INTERVIEW_SYSTEM,
                temperature=0.3,
            )
        except Exception as exc:
            logger.error("interview_gemini_failed", error=str(exc))
            raise InterviewServiceError("AI evaluation failed.") from exc
        result["overall_score"] = max(0, min(100, int(result.get("overall_score", 0))))
        for k in result["dimensions"]:
            result["dimensions"][k] = max(0, min(100, int(result["dimensions"][k])))
        result["question_text"] = question["text"]
        return result
