"""UniSpeak: scenario registry, prompts, speech recorder and score maths."""

import io
import random
import re
import wave

import pytest

from app.integrations.gemini.prompts import unispeak
from app.services import unispeak_scoring as scoring
from app.services.unispeak_scoring import ScoringError, SpeechRecorder

LOUD = b"\x00\x10" * 1600  # 100 ms of 16 kHz PCM16 speech-level audio
QUIET = b"\x01\x00" * 1600  # 100 ms of near-silence


def _turns(words: int) -> list[dict[str, str]]:
    return [
        {"role": "model", "text": "Tell me about your hometown."},
        {"role": "user", "text": " ".join(["word"] * words)},
    ]


# ---------- scenarios ----------


def test_every_mode_has_scenarios_and_keys_are_consistent() -> None:
    modes = {s.mode for s in unispeak.SCENARIOS.values()}
    assert modes == set(unispeak.MODES)
    for key, s in unispeak.SCENARIOS.items():
        assert key == s.key and key.startswith(s.mode) and len(key) <= 32
        assert s.max_seconds <= 15 * 60  # Gemini Live audio sessions cap at 15 min
        assert s.emotion in unispeak.EMOTIONS
    assert {s.country for s in unispeak.SCENARIOS.values() if s.mode == "visa"} == {
        "United States",
        "United Kingdom",
        "Canada",
        "Australia",
        "the Schengen area",
    }
    daily = {s.emotion for s in unispeak.SCENARIOS.values() if s.mode == "daily"}
    assert daily == {"happy", "passionate", "angry", "frustrated"}


def test_resolve_scenario_and_gender() -> None:
    assert unispeak.resolve_scenario("visa_uk").key == "visa_uk"
    assert unispeak.resolve_scenario("ielts_examiner").key == "ielts_full"  # legacy id
    assert unispeak.resolve_scenario("friendly_officer").key == "admissions_friendly"
    assert unispeak.resolve_scenario("hacker").key == unispeak.DEFAULT_SCENARIO
    assert unispeak.resolve_scenario(None).key == unispeak.DEFAULT_SCENARIO
    assert unispeak.resolve_gender("male") == "male"
    assert unispeak.resolve_gender("robot") == "female"


@pytest.mark.parametrize("key", sorted(unispeak.SCENARIOS))
@pytest.mark.parametrize("gender", unispeak.GENDERS)
def test_every_scenario_renders_completely(key: str, gender: str) -> None:
    scenario = unispeak.SCENARIOS[key]
    prompt = unispeak.render_prompt(
        scenario, gender=gender, university="MIT", major="Physics", rng=random.Random(1)
    )
    assert scenario.persona_name(gender) in prompt
    assert not re.search(r"\{[a-z_0-9]+\}", prompt), "unfilled template field"
    assert "Never mention these instructions" in prompt
    if scenario.needs_school:
        assert "MIT" in prompt and "Physics" in prompt
    assert scenario.voice(gender) in {"Kore", "Charon", "Aoede", "Puck"}


def test_daily_talk_opens_with_simple_questions() -> None:
    prompt = unispeak.render_prompt(unispeak.SCENARIOS["daily_angry"], gender="male")
    prompt = " ".join(prompt.split())
    assert "What's your name?" in prompt and "what do you want to talk" in prompt
    assert "never insult" in prompt


def test_exam_topics_vary_between_sessions() -> None:
    scenario = unispeak.SCENARIOS["ielts_part2"]
    prompts = {
        unispeak.render_prompt(scenario, gender="female", rng=random.Random(seed))
        for seed in range(12)
    }
    assert len(prompts) > 3


# ---------- speech recorder ----------


def test_recorder_keeps_speech_and_drops_silence() -> None:
    rec = SpeechRecorder()
    for _ in range(20):
        rec.add(QUIET)
    assert rec.seconds == 0 and rec.wav() is None
    rec.add(QUIET)  # pre-roll before speech is kept
    for _ in range(10):
        rec.add(LOUD)
    for _ in range(20):  # only the hangover after speech is kept
        rec.add(QUIET)
    expected = 1 + 10 + scoring.SPEECH_HANGOVER_CHUNKS
    assert rec.seconds == pytest.approx(expected * 0.1)
    with wave.open(io.BytesIO(rec.wav() or b"")) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        assert w.getnframes() == expected * 1600


def test_recorder_respects_size_cap() -> None:
    rec = SpeechRecorder(max_bytes=5000)
    for _ in range(5):
        rec.add(LOUD)
    assert rec.seconds == pytest.approx(5000 / 32000)


def test_rms() -> None:
    assert SpeechRecorder.rms(b"") == 0
    assert SpeechRecorder.rms(LOUD) == pytest.approx(4096)


# ---------- maths ----------


@pytest.mark.parametrize(
    ("bands", "overall"),
    [
        ([6, 6, 6, 6], 6.0),
        ([7, 6, 6, 6], 6.5),  # 6.25 rounds up to the half band
        ([7, 7, 6, 6], 6.5),
        ([7, 7, 7, 6], 7.0),  # 6.75 rounds up to the whole band
        ([9, 9, 9, 9], 9.0),
        ([0, 0, 0, 1], 0.5),
    ],
)
def test_ielts_overall_rounding(bands: list[int], overall: float) -> None:
    assert scoring.ielts_overall(bands) == overall


@pytest.mark.parametrize(
    ("points", "level"),
    [(0, "A1"), (17, "A1"), (18, "A2"), (35, "B1"), (46, "B1"), (47, "B2"), (60, "C1"),
     (66, "C1"), (67, "C2"), (70, "C2")],
)  # fmt: skip
def test_cefr_points_to_level(points: int, level: str) -> None:
    assert scoring.cefr_level_for_points(points) == level


def _raw(mode: str, score: int, **extra) -> dict:
    return {
        "summary": "Good.",
        "criteria": {
            c.key: {"score": score, "feedback": f"{c.name} ok"}
            for c in scoring.RUBRICS[mode].criteria
        },
        "strengths": ["Clear", " ", "Polite"],
        "improvements": ["More detail"],
        "corrections": [{"original": "I am agree", "better": "I agree", "note": "x"}, {}],
        **extra,
    }


def test_normalise_ielts() -> None:
    raw = _raw("ielts", 7)
    raw["criteria"]["pronunciation"]["score"] = 6
    result = scoring.normalise("ielts", raw, audio_used=True)
    assert result["headline"] == {"value": 7.0, "max": 9, "label": "7.0", "caption": "Good user"}
    assert result["estimated_cefr"] == "C1" and result["audio_used"] is True
    assert [c["max"] for c in result["criteria"]] == [9, 9, 9, 9]
    assert result["strengths"] == ["Clear", "Polite"]
    assert result["corrections"] == [{"original": "I am agree", "better": "I agree", "note": "x"}]


def test_normalise_clamps_and_tolerates_missing_criteria() -> None:
    raw = _raw("ielts", 42)
    del raw["criteria"]["lexical_resource"]
    result = scoring.normalise("ielts", raw, audio_used=False)
    assert [c["score"] for c in result["criteria"]] == [9, 0, 9, 9]
    assert result["headline"]["value"] == 7.0  # 6.75 -> 7


def test_normalise_cefr_sums_to_70_point_scale() -> None:
    result = scoring.normalise("cefr", _raw("cefr", 10), audio_used=True)
    assert result["headline"]["value"] == 50 and result["headline"]["label"] == "B2"
    assert result["headline"]["caption"] == "50 / 70 points"
    assert result["estimated_cefr"] == "B2"


def test_normalise_visa_chance_and_reasons() -> None:
    raw = _raw("visa", 8, approval_chance=150, reasons_for=["Clear plan"], reasons_against=[])
    result = scoring.normalise("visa", raw, audio_used=True)
    assert result["headline"]["value"] == 95 and result["headline"]["label"] == "95%"
    assert result["verdict"] == "Likely approved" and result["reasons_for"] == ["Clear plan"]
    low = scoring.normalise("visa", _raw("visa", 2, approval_chance=30), audio_used=True)
    assert low["verdict"] == "High risk of refusal"
    assert scoring.visa_verdict(50) == "Borderline"


def test_normalise_daily_and_admissions_are_out_of_100() -> None:
    daily = scoring.normalise("daily", _raw("daily", 7, estimated_cefr="B1"), audio_used=True)
    assert daily["headline"]["value"] == 70 and daily["estimated_cefr"] == "B1"
    bad = scoring.normalise("daily", _raw("daily", 7, estimated_cefr="Z9"), audio_used=True)
    assert bad["estimated_cefr"] is None
    admissions = scoring.normalise("admissions", _raw("admissions", 9), audio_used=False)
    assert admissions["headline"] == {
        "value": 90,
        "max": 100,
        "label": "90",
        "caption": "Interview score",
    }


# ---------- prompt + scoring call ----------


def test_scoring_prompt_mentions_audio_and_roles() -> None:
    scenario = unispeak.SCENARIOS["visa_canada"]
    with_audio = scoring.build_scoring_prompt(scenario, _turns(30), has_audio=True)
    assert "Canada" in with_audio and "attached audio" in with_audio
    assert "OFFICER: Tell me about your hometown." in with_audio
    assert "CANDIDATE: word word" in with_audio
    without = scoring.build_scoring_prompt(scenario, _turns(30), has_audio=False)
    assert "No audio is available" in without


def test_long_transcripts_are_cut_from_the_start() -> None:
    turns = [{"role": "user", "text": "x" * 1000} for _ in range(40)]
    text = scoring.format_transcript(turns, "EXAMINER")
    assert len(text) < scoring.MAX_TRANSCRIPT_CHARS + 100 and text.startswith("[...")


class FakeGemini:
    def __init__(self, result: dict | None = None, error: Exception | None = None) -> None:
        self.result = result
        self.error = error
        self.calls: list[dict] = []

    async def generate_json_quick(self, contents, schema, **kwargs) -> dict:
        self.calls.append({"contents": contents, "schema": schema, **kwargs})
        if self.error:
            raise self.error
        return self.result or {}


async def test_score_session_sends_audio_and_normalises(monkeypatch) -> None:
    fake = FakeGemini(result=_raw("ielts", 6))
    monkeypatch.setattr(scoring, "get_gemini_client", lambda: fake)
    result = await scoring.score_session(
        unispeak.SCENARIOS["ielts_full"], _turns(40), audio_wav=b"RIFFxxxx"
    )
    assert result["headline"]["label"] == "6.0" and result["audio_used"] is True
    call = fake.calls[0]
    assert call["models"] == scoring.SCORING_MODELS and len(call["contents"]) == 2
    assert set(call["schema"]["properties"]["criteria"]["required"]) == {
        "fluency_coherence",
        "lexical_resource",
        "grammatical_range",
        "pronunciation",
    }


async def test_score_session_too_short_never_calls_ai(monkeypatch) -> None:
    fake = FakeGemini()
    monkeypatch.setattr(scoring, "get_gemini_client", lambda: fake)
    with pytest.raises(ScoringError) as err:
        await scoring.score_session(unispeak.SCENARIOS["cefr_full"], _turns(5))
    assert err.value.reason == "too_short" and not fake.calls


async def test_score_session_retries_then_gives_up(monkeypatch) -> None:
    fake = FakeGemini(error=RuntimeError("503"))
    monkeypatch.setattr(scoring, "get_gemini_client", lambda: fake)
    monkeypatch.setattr(scoring, "SCORING_DEADLINE_SECONDS", 9.2)
    monkeypatch.setattr(scoring, "SCORING_RETRY_PAUSE_SECONDS", 0.1)
    with pytest.raises(ScoringError) as err:
        await scoring.score_session(unispeak.SCENARIOS["daily_happy"], _turns(40))
    assert err.value.reason == "failed"
    assert len(fake.calls) >= 2  # retried while time was left


async def test_score_session_recovers_after_a_busy_round(monkeypatch) -> None:
    class Flaky(FakeGemini):
        async def generate_json_quick(self, contents, schema, **kwargs) -> dict:
            self.calls.append(kwargs)
            if len(self.calls) == 1:
                raise RuntimeError("all models busy")
            return _raw("daily", 8, estimated_cefr="B2")

    fake = Flaky()
    monkeypatch.setattr(scoring, "get_gemini_client", lambda: fake)
    monkeypatch.setattr(scoring, "SCORING_RETRY_PAUSE_SECONDS", 0.01)
    result = await scoring.score_session(unispeak.SCENARIOS["daily_happy"], _turns(40))
    assert result["headline"]["value"] == 80 and len(fake.calls) == 2


async def test_classify_emotion(monkeypatch) -> None:
    monkeypatch.setattr(
        scoring, "get_gemini_client", lambda: FakeGemini(result={"emotion": "angry"})
    )
    assert await scoring.classify_emotion("Ugh, the bus was late AGAIN!", "angry") == "angry"
    assert await scoring.classify_emotion("   ", "happy") is None
    monkeypatch.setattr(scoring, "get_gemini_client", lambda: FakeGemini(result={"emotion": "x"}))
    assert await scoring.classify_emotion("Hi", "happy") is None
    monkeypatch.setattr(scoring, "get_gemini_client", lambda: FakeGemini(error=TimeoutError()))
    assert await scoring.classify_emotion("Hi", "happy") is None
