"""Seed universities: QS Top 100 (full details) + the rest of the QS Top 1000 (basic info).

Run inside the API container:
    docker compose exec -T uniprism-api python -m app.data.seed.seed_universities

Idempotent: universities are matched by normalized name variants; existing rows are
updated, never duplicated. Country names are translated Uzbek -> English on load
(see app/data/countries_uz_en.py); the JSON files are left untouched.

Inputs (in backend/app/data/):
  * qs_top100_en.json  — REQUIRED. List of dicts with full details.
  * qs_top1000.json    — OPTIONAL. List of dicts with at least
                         {"name": str, "qs_rank": int | null, "country": str}.
  * qs_details_extra.json — OPTIONAL. Full details for universities beyond the top
                         100 (QS ~101-200), made by app/data/generate_university_details.py.
                         Matched by name; qs_rank and country in the DB are kept.
"""

import asyncio
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from sqlalchemy import func, select

from app.data.countries_uz_en import to_english
from app.db.session import AsyncSessionLocal, engine
from app.models.university import University

DATA_DIR = Path(__file__).resolve().parent.parent
TOP100_JSON = DATA_DIR / "qs_top100_en.json"
TOP1000_JSON = DATA_DIR / "qs_top1000.json"
EXTRA_JSON = DATA_DIR / "qs_details_extra.json"

DETAIL_FIELDS = (
    "qs_rank",
    "country",
    "city",
    "founded",
    "type",
    "fields",
    "famous_for",
    "admission_requirements",
    "language_requirements",
    "tuition",
    "financial_aid",
    "international_opportunities",
    "additional",
    "website",
    "images",
)
BASIC_FIELDS = ("qs_rank", "country", "city", "website")
# Generated details: never touch rank/country (they come from the QS list).
EXTRA_FIELDS = (*(f for f in DETAIL_FIELDS if f not in ("qs_rank", "country")), "description")

# Same university, spelled differently in the two source files
# (qs_top1000.json name -> qs_top100_en.json name). Found by dry-run: same QS rank.
NAME_ALIASES = {
    "Nanyang Technological University, Singapore (NTU Singapore)": "Nanyang Technological University (NTU)",
    "The University of New South Wales (UNSW Sydney)": "UNSW Sydney",
    "EPFL – École polytechnique fédérale de Lausanne": "EPFL",
    "The London School of Economics and Political Science (LSE)": "London School of Economics (LSE)",
    "KFUPM": "King Fahd University of Petroleum and Minerals (KFUPM)",
    "Trinity College Dublin, The University of Dublin": "Trinity College Dublin",
    "Universität Heidelberg": "Heidelberg University",
    "Freie Universitaet Berlin": "Freie Universität Berlin",
}


def log(msg: str) -> None:
    # Plain print + flush: structlog output was invisible under `python -c`,
    # which is why earlier runs looked "silent".
    print(f"[seed_universities] {msg}", flush=True)


def _load(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):  # tolerate {"universities": [...]}
        data = data.get("universities") or data.get("data") or []
    if not isinstance(data, list):
        raise ValueError(f"{path.name}: expected a JSON list, got {type(data).__name__}")
    return [u for u in data if isinstance(u, dict) and (u.get("name") or "").strip()]


def _translate_countries(unis: list[dict[str, Any]], label: str) -> None:
    unknown: dict[str, int] = {}
    for u in unis:
        en, known = to_english(u.get("country"))
        if not known:
            unknown[en] = unknown.get(en, 0) + 1
        u["country"] = en
    if unknown:
        log(f"WARNING {label}: untranslated countries kept as-is: {unknown}")


def _ascii(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return re.sub(r"^the ", "", s)


def name_keys(name: str) -> set[str]:
    """Match keys for a university name, so that e.g.
    "UCL (University College London)", "University College London" and
    "The University of Melbourne" / "University of Melbourne" collide.
    Bare acronyms are NOT used as keys (NTU = Nanyang *and* National Taiwan)."""
    keys = {_ascii(name)}
    outside = re.sub(r"\([^)]*\)", " ", name)
    if _ascii(outside):
        keys.add(_ascii(outside))
    for inner in re.findall(r"\(([^)]*)\)", name):
        if len(inner.split()) >= 3:  # spelled-out name, not an acronym
            keys.add(_ascii(inner))
    keys.discard("")
    return keys


def _fill_missing_ranks(unis: list[dict[str, Any]]) -> int:
    """The top-100 file omits qs_rank for tied positions (e.g. "=2").
    The list is in rank order and every present rank equals its 1-based
    position, so use the position as the rank."""
    filled = 0
    for pos, u in enumerate(unis, start=1):
        if not isinstance(u.get("qs_rank"), int):
            u["qs_rank"] = pos
            filled += 1
    return filled


async def _upsert(
    session, unis: list[dict[str, Any]], fields: tuple[str, ...], overwrite: bool
) -> tuple[int, int, int]:
    existing: dict[str, University] = {}
    for row in (await session.execute(select(University))).scalars().all():
        for k in name_keys(row.name):
            existing.setdefault(k, row)
    created = updated = skipped = 0
    for u in unis:
        name = u["name"].strip()[:255]
        keys = name_keys(name)
        if name in NAME_ALIASES:
            keys |= name_keys(NAME_ALIASES[name])
        row = next((existing[k] for k in keys if k in existing), None)
        if row is None:
            row = University(name=name, country=(u.get("country") or "Unknown")[:64])
            for key in fields:
                if u.get(key) is not None:
                    setattr(row, key, u[key])
            if row.images is None:
                row.images = []
            session.add(row)
            for k in keys:
                existing.setdefault(k, row)
            created += 1
        elif overwrite:
            for key in fields:
                if u.get(key) is not None:
                    setattr(row, key, u[key])
            updated += 1
        else:
            skipped += 1
    await session.commit()
    return created, updated, skipped


async def seed() -> int:
    log(f"data dir: {DATA_DIR}")
    if not TOP100_JSON.exists():
        raise FileNotFoundError(
            f"{TOP100_JSON} not found — is it in the image? Rebuild with "
            "`docker compose build uniprism-api`."
        )

    async with AsyncSessionLocal() as session:
        top100 = _load(TOP100_JSON)
        filled = _fill_missing_ranks(top100)
        _translate_countries(top100, TOP100_JSON.name)
        log(
            f"{TOP100_JSON.name}: {len(top100)} entries ({filled} missing ranks inferred from position)"
        )
        c, u, _ = await _upsert(session, top100, DETAIL_FIELDS, overwrite=True)
        log(f"top100: created={c} updated={u}")

        if TOP1000_JSON.exists():
            rest = _load(TOP1000_JSON)
            _translate_countries(rest, TOP1000_JSON.name)
            log(f"{TOP1000_JSON.name}: {len(rest)} entries")
            # Never overwrite the detailed top-100 rows with basic data.
            c, _, s = await _upsert(session, rest, BASIC_FIELDS, overwrite=False)
            log(f"top1000: created={c} skipped_existing={s}")
        else:
            log(f"WARNING: {TOP1000_JSON} not found — only the top-100 file was seeded")

        if EXTRA_JSON.exists():
            extra = _load(EXTRA_JSON)
            c, u, _ = await _upsert(session, extra, EXTRA_FIELDS, overwrite=True)
            log(f"{EXTRA_JSON.name}: {len(extra)} entries, created={c} updated={u}")
            if c:
                log(
                    f"WARNING {EXTRA_JSON.name}: {c} names matched no existing row and were created"
                )

        total = (await session.execute(select(func.count(University.id)))).scalar_one()
        # Sanity: two rows with the same QS rank and country are likely one
        # university under two spellings — report them for a manual look.
        dupes = (
            await session.execute(
                select(University.qs_rank, University.country, func.array_agg(University.name))
                # Below ~100 QS uses ties and bands (e.g. 801-850), so shared
                # ranks are expected there; only flag the precisely-ranked top.
                .where(University.qs_rank.is_not(None), University.qs_rank <= 100)
                .group_by(University.qs_rank, University.country)
                .having(func.count() > 1)
            )
        ).all()
        for rank, country, names in dupes:
            log(f"CHECK possible duplicate at rank {rank} ({country}): {names}")
    await engine.dispose()
    log(f"DONE — universities in DB: {total}")
    return total


if __name__ == "__main__":
    try:
        asyncio.run(seed())
    except Exception as exc:
        log(f"FAILED: {exc!r}")
        sys.exit(1)
