"""UniSpeak: scenario registry, prompts, speech recorder and score maths."""

import io
import random
import re
import wave
from pathlib import Path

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
        assert s.max_seconds <= 16 * 60  # sessions resume across Gemini's ~10 min limit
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


def _plan(key: str, gender: str = "female", seed: int = 1, **kw: object) -> unispeak.SessionPlan:
    return unispeak.build_plan(
        unispeak.SCENARIOS[key],
        gender=gender,
        university="MIT",
        major="Physics",
        rng=random.Random(seed),
        **kw,  # type: ignore[arg-type]
    )


def _all_text(plan: unispeak.SessionPlan) -> str:
    return " ".join([plan.prompt, *(s.cue for s in plan.stages)])


@pytest.mark.parametrize("key", sorted(unispeak.SCENARIOS))
@pytest.mark.parametrize("gender", unispeak.GENDERS)
def test_every_scenario_builds_a_complete_plan(key: str, gender: str) -> None:
    scenario = unispeak.SCENARIOS[key]
    plan = _plan(key, gender)
    text = _all_text(plan)
    assert scenario.persona_name(gender) in plan.prompt
    assert not re.search(r"\{[a-z_0-9]+\}", text), "unfilled template field"
    assert "Never mention these instructions" in plan.prompt
    assert unispeak.CUE_PREFIX in plan.prompt  # the model knows what cues are
    if scenario.needs_school:
        assert "MIT" in plan.prompt and "Physics" in plan.prompt
    assert scenario.voice(gender) in {"Kore", "Charon", "Aoede", "Puck"}
    assert plan.stages and plan.stages[0].kind in ("talk", "say")
    for stage in plan.stages:
        assert stage.kind in ("talk", "say", "ask", "prep", "close")
        assert stage.kind == "prep" or stage.cue.startswith(unispeak.CUE_PREFIX)
        assert stage.kind not in ("ask", "prep", "talk") or stage.seconds > 0
    # Timed stages always fit inside the session's hard cap, and every plan
    # ends with a closing stage (an exam's goodbye, Daily Talk's summary).
    assert sum(s.seconds for s in plan.stages) < scenario.max_seconds
    assert plan.stages[-1].kind == "close"


@pytest.mark.parametrize("emotion", ["happy", "passionate", "angry", "frustrated"])
def test_every_daily_persona_is_an_adaptive_bilingual_teacher(emotion: str) -> None:
    prompt = " ".join(_plan(f"daily_{emotion}").prompt.split())
    assert "What's your name?" in prompt
    assert "A1, A2, B1, B2, C1 or C2" in prompt  # level detection
    assert "switch to Uzbek at once" in prompt and "English only" in prompt
    assert "ONE new word, phrase or grammar point" in prompt
    assert "Never ask them to repeat the same sentence twice" in prompt
    assert "In Uzbek: 'Men ketyapman' degani." in prompt  # correction pattern
    assert "family, hobbies" in prompt  # real conversation about their life


def test_daily_talk_ends_with_a_summary() -> None:
    uz = _plan("daily_happy", uzbek=True).stages[-1]
    en = _plan("daily_happy", uzbek=False).stages[-1]
    assert uz.kind == en.kind == "close"
    assert unispeak.DAILY_SUMMARY_UZ in uz.cue and "Uzbek" in uz.cue
    assert unispeak.DAILY_SUMMARY_EN in en.cue and "Uzbek" not in en.cue


def test_gentle_moods_never_insult() -> None:
    prompt = " ".join(_plan("daily_happy", "male").prompt.split())
    assert "never insult, threaten" in prompt
    assert "iplos" not in prompt


def test_angry_teacher_is_a_harsh_roleplay_with_limits() -> None:
    prompt = " ".join(_plan("daily_angry", "female").prompt.split())
    for word in ("iplos", "tentak", "ahmoq", "noshukur", "dangasa", "lapashang"):
        assert word in prompt
    assert "ALWAYS followed by the clear explanation" in prompt
    assert "Never apologise" in prompt and "never admit you were wrong" in prompt
    assert "ChatGPT" in prompt and "I am UniSpeak, the best teacher!" in prompt
    assert "no swearing" in prompt and "drop the insults" in prompt
    assert "never insult, threaten" not in prompt


def test_uzbek_help_is_optional() -> None:
    with_uz = _plan("daily_happy", uzbek=True).prompt
    without = _plan("daily_happy", uzbek=False).prompt
    assert "Uzbek" in with_uz and "switch to Uzbek" in with_uz
    assert "Uzbek" not in without and "English only" in without
    exam = _plan("cefr_full", uzbek=True).prompt
    assert "Uzbek" in exam and "Run everything in English" in exam


def test_cefr_follows_the_exact_multilevel_format() -> None:
    plan = _plan("cefr_full")
    timed = [(s.part, s.kind, s.seconds) for s in plan.stages if s.kind in ("ask", "prep")]
    assert timed == [
        ("Part 1.1", "ask", 30),
        ("Part 1.1", "ask", 30),
        ("Part 1.1", "ask", 30),
        ("Part 1.2", "ask", 45),
        ("Part 1.2", "ask", 30),
        ("Part 1.2", "ask", 30),
        ("Part 2", "prep", 60),
        ("Part 2", "ask", 120),
        ("Part 3", "prep", 60),
        ("Part 3", "ask", 120),
    ]
    assert plan.parts == ["Part 1.1", "Part 1.2", "Part 2", "Part 3", "Finish"]
    picture = next(s.card for s in plan.stages if s.part == "Part 1.2")
    assert picture is not None and picture.kind == "picture" and len(picture.images) == 2
    assert picture.as_dict()["images"] == list(picture.images)
    debate = next(s.card for s in plan.stages if s.part == "Part 3")
    assert debate is not None and len(debate.pros) == 3 and len(debate.cons) == 3
    # Every part is announced, so the scorer can tell the parts apart.
    cues = " ".join(s.cue for s in plan.stages)
    assert all(f"Part {p}" in cues for p in ("1.1", "1.2", "2", "3"))
    # About 12 minutes in total (answers, preparation and the examiner's turns).
    assert 9 * 60 <= sum(s.seconds for s in plan.stages) <= 12 * 60


def test_ielts_part2_shows_the_cue_card_through_prep_and_talk() -> None:
    plan = _plan("ielts_part2")
    part2 = [s for s in plan.stages if s.part == "Part 2"]
    assert [s.kind for s in part2] == ["say", "prep", "ask", "ask"]
    card = part2[0].card
    assert card is not None and card.kind == "cue_card" and card.intro == "You should say:"
    assert len(card.bullets) == 4 and card.bullets[-1].startswith("and explain")
    assert part2[1].card == card and part2[2].card == card
    assert (part2[1].seconds, part2[2].seconds) == (60, 120)
    as_dict = card.as_dict()
    assert as_dict["title"] == card.title and as_dict["bullets"] == list(card.bullets)


def test_visa_is_short_and_one_question_at_a_time() -> None:
    for key in ("visa_us", "visa_uk", "visa_canada", "visa_australia", "visa_schengen"):
        plan = _plan(key)
        assert unispeak.SCENARIOS[key].max_seconds <= 5 * 60
        assert "strictly ONE question per turn" in plan.prompt
        assert unispeak.is_closing_line(
            "Thank you, that is all. You will be informed of the decision."
        )


FRONTEND_PUBLIC = Path(__file__).resolve().parents[3] / "frontend" / "public" / "unispeak"


def test_cefr_bank_is_complete_and_well_formed() -> None:
    bank = unispeak.CEFR_BANK
    assert len(bank.part1_sets) == 10 and all(len(s) == 3 for s in bank.part1_sets)
    assert all(len(bank.part1_pools[name]) >= 20 for name in unispeak.CEFR_POOL_ORDER)
    assert len(bank.pictures) >= 20 and len(bank.topics) >= 100 and len(bank.debates) >= 100
    for item in (*bank.pictures, *bank.topics, *bank.debates):
        assert item.weight >= 1
    for picture in (p.value for p in bank.pictures):
        assert len(picture.images) == 2 and all(d.strip() for d in picture.descriptions)
        assert all(q.endswith(("?", ".")) for q in picture.questions)
    for topic in (t.value for t in bank.topics):
        assert topic.title.endswith((".", "?")) and 2 <= len(topic.questions) <= 4
    for debate in (d.value for d in bank.debates):
        assert len(debate.pros) == 3 and len(debate.cons) == 3
        assert all(p == p.strip() and len(p) > 15 for p in debate.pros + debate.cons)
    texts = [d.value.statement for d in bank.debates] + [t.value.title for t in bank.topics]
    assert all("{" not in t and "}" not in t for t in texts)  # prompts are str.format()-ed


def test_cefr_pictures_exist_in_the_frontend() -> None:
    if not FRONTEND_PUBLIC.is_dir():
        pytest.skip("frontend is not checked out next to the backend")
    for picture in (p.value for p in unispeak.CEFR_BANK.pictures):
        for image in picture.images:
            assert (FRONTEND_PUBLIC / image).is_file(), image


def test_cefr_part1_follows_the_exam_pattern() -> None:
    pools = {name: {w.value for w in unispeak.CEFR_BANK.part1_pools[name]}
             for name in unispeak.CEFR_POOL_ORDER}  # fmt: skip
    real_sets = composed = 0
    for seed in range(200):
        questions = unispeak.cefr_part1_questions(random.Random(seed))
        if questions in unispeak.CEFR_BANK.part1_sets:
            real_sets += 1
            continue
        composed += 1
        order = unispeak.CEFR_POOL_ORDER
        assert all(q in pools[name] for q, name in zip(questions, order, strict=True))
    assert 20 < real_sets < 90 and composed > 100


def test_frequent_cefr_topics_come_up_most() -> None:
    rng = random.Random(7)
    counts: dict[str, int] = {}
    for _ in range(3000):
        statement = unispeak._pick(rng, unispeak.CEFR_BANK.debates).statement
        counts[statement] = counts.get(statement, 0) + 1
    top = max(counts, key=counts.__getitem__)
    assert top == "Public transport should be free for everyone."


def test_exam_topics_vary_between_sessions() -> None:
    plans = {_all_text(_plan("ielts_part2", seed=seed)) for seed in range(12)}
    assert len(plans) > 3
    cefr = {_all_text(_plan("cefr_full", seed=seed)) for seed in range(12)}
    assert len(cefr) > 3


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
    [(0, "A1"), (19, "A1"), (20, "A2"), (37, "A2"), (38, "B1"), (50, "B1"), (51, "B2"),
     (64, "B2"), (65, "C1"), (75, "C1")],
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


def test_normalise_keeps_uzbek_summary_and_daily_lesson_items() -> None:
    raw = _raw("daily", 7, estimated_cefr="A2", summary_uz="Yaxshi.", learned=["a", " ", "b"])
    daily = scoring.normalise("daily", raw, audio_used=True)
    assert daily["summary_uz"] == "Yaxshi." and daily["learned"] == ["a", "b"]
    ielts = scoring.normalise("ielts", _raw("ielts", 7, learned=["x"]), audio_used=True)
    assert ielts["learned"] == [] and ielts["summary_uz"] == ""


def test_scoring_prompt_asks_for_uzbek_summary_and_lesson_items() -> None:
    turns = [{"role": "model", "text": "Hi"}, {"role": "user", "text": "Hello"}]
    daily = scoring.build_scoring_prompt(unispeak.SCENARIOS["daily_angry"], turns, has_audio=False)
    exam = scoring.build_scoring_prompt(unispeak.SCENARIOS["cefr_full"], turns, has_audio=False)
    assert "summary_uz" in daily and "- learned:" in daily
    assert "summary_uz" in exam and "- learned:" not in exam
    assert "learned" in scoring._schema(scoring.RUBRICS["daily"], "daily")["required"]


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


def test_cefr_raw_points_convert_to_75() -> None:
    assert [scoring.cefr_points(r) for r in (0, 8, 12, 16, 20, 21, 99)] == [
        0,
        29,
        43,
        57,
        71,
        75,
        75,
    ]


def test_normalise_cefr_scores_each_part_like_the_exam() -> None:
    raw = _raw("cefr", 4)  # B2 in every part
    result = scoring.normalise("cefr", raw, audio_used=True)
    assert [(c["key"], c["max"]) for c in result["criteria"]] == [
        ("part1_1", 5),
        ("part1_2", 5),
        ("part2", 5),
        ("part3", 6),
    ]
    assert result["headline"]["value"] == 57 and result["headline"]["max"] == 75
    assert result["headline"]["label"] == "B2" and result["estimated_cefr"] == "B2"
    assert result["headline"]["caption"] == "57 / 75 points"
    top = scoring.normalise("cefr", _raw("cefr", 99), audio_used=True)  # clamped per part
    assert [c["score"] for c in top["criteria"]] == [5, 5, 5, 6]
    assert top["headline"]["value"] == 75 and top["headline"]["label"] == "C1"


@pytest.mark.parametrize(
    ("scores", "level"),
    [((1, 1, 1, 1), "A1"), ((2, 2, 2, 2), "A2"), ((3, 3, 3, 3), "B1"), ((4, 4, 4, 4), "B2"),
     ((4, 4, 4, 5), "B2"), ((5, 5, 5, 5), "C1"), ((5, 5, 5, 6), "C1")],
)  # fmt: skip
def test_cefr_level_descriptors_land_in_their_level(scores: tuple, level: str) -> None:
    # A candidate at one level in every part gets that level overall.
    raw = _raw("cefr", 0)
    for key, score in zip(("part1_1", "part1_2", "part2", "part3"), scores, strict=True):
        raw["criteria"][key]["score"] = score
    assert scoring.normalise("cefr", raw, audio_used=True)["estimated_cefr"] == level
    instructions = scoring.RUBRICS["cefr"].instructions
    assert f"{scores[0]} = {level}" in instructions


def test_cefr_scoring_prompt_gives_each_part_its_range() -> None:
    turns = [{"role": "model", "text": "Now Part 1.1"}, {"role": "user", "text": "Hello"}]
    prompt = scoring.build_scoring_prompt(unispeak.SCENARIOS["cefr_full"], turns, has_audio=True)
    assert "part1_1 (Part 1.1 · Personal questions, 0-5)" in prompt
    assert "part3 (Part 3 · Argument, 0-6)" in prompt
    ielts = scoring.build_scoring_prompt(unispeak.SCENARIOS["ielts_full"], turns, has_audio=True)
    assert "(Fluency & Coherence, 0-9)" in ielts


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
