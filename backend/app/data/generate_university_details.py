"""
Generate detailed (Uzbek) info for universities that only have basic data.

Run inside the API image with the data dir mounted, so the output lands in the repo:
    docker compose run --rm --no-deps \
        -v /home/uniprism/backend/app/data:/app/app/data \
        uniprism-api python -m app.data.generate_university_details --limit 100

Reads the target rows from the DB (read-only): the next `--limit` universities by
QS rank that have no details yet. Writes app/data/qs_details_extra.json, which
seed_universities.py then applies. Re-running resumes: entries already in the
file are kept, so only missing ones are generated.

Where the facts come from (to keep hallucination out of hard facts):
  * Wikidata  — official website (P856), founding year (P571), public/private (P31).
  * Wikimedia Commons — campus photos: the item's image (P18) + its Commons category.
  * qs_top100_en.json — the hand-written "Umumiy (<country>)" admission paragraph
    for the same country is appended verbatim when one exists.
  * Gemini    — descriptive text only (famous for, fields, requirements, aid…).
    Numbers it gives are ranges and tuition is marked as approximate.
"""

import argparse
import asyncio
import json
import re
import sys
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import and_, select

from app.data.countries_uz_en import to_english
from app.db.session import AsyncSessionLocal, engine
from app.integrations.gemini import get_gemini_client
from app.models.university import University

DATA_DIR = Path(__file__).resolve().parent
OUT_JSON = DATA_DIR / "qs_details_extra.json"
TOP100_JSON = DATA_DIR / "qs_top100_en.json"

UA = {"User-Agent": "UniPrismDataBot/1.0 (https://uniprism.site; university info seeding)"}
WIKI_API = "https://en.wikipedia.org/w/api.php"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"

# Wikidata "instance of" values → our `type` label.
# Labels checked against Wikidata (an earlier version had Q23002054 — "private
# not-for-profit educational institution" — in the public set).
PUBLIC_QIDS = {"Q875538", "Q62078547"}  # public university, public research university
PRIVATE_QIDS = {
    "Q902104",
    "Q23002042",
    "Q23002054",
}  # private university, private educational institution, private not-for-profit

IMAGE_SKIP = re.compile(
    r"logo|seal|emblem|coat[_ ]of[_ ]arms|crest|flag|map|wappen|signature|icon|diagram|chart|"
    r"portrait|ceremony|fundrais|earthquake|protest|poster|meeting|conference|students? at|graduation|team|"
    r"manuscript|painting|anzeige|advert|newspaper| at the |\(1\d{3}[-–]1\d{3}\)",
    re.I,
)
# Campus photos first: buildings and grounds read best in the gallery.
IMAGE_PREFER = re.compile(
    r"campus|hall|building|library|gate|main|aerial|view|tower|quad|court|college|universit|faculty|"
    r"gebäude|bâtiment|edificio|kampus|panorama",
    re.I,
)
GENERIC_NAME_WORDS = {
    "university",
    "universite",
    "universitat",
    "universidad",
    "college",
    "institute",
    "of",
    "the",
    "and",
    "de",
    "di",
    "technology",
}

# Wikipedia search picked the wrong article for these (found by reviewing
# wiki_title in the output): DB name -> correct English Wikipedia title.
WIKI_TITLE_OVERRIDES = {
    "University of St Andrews": "University of St Andrews",
    "University of Oslo": "University of Oslo",
    "Western University": "University of Western Ontario",
    "Universiti Teknologi Malaysia (UTM)": "Universiti Teknologi Malaysia",
    "Indian Institute of Technology Madras (IITM)": "IIT Madras",
    "National Yang Ming Chiao Tung University (NYCU Taiwan)": "National Yang Ming Chiao Tung University",
    "Universidad de Chile": "University of Chile",
    "Tecnológico de Monterrey": "Monterrey Institute of Technology and Higher Education",
    "Université catholique de Louvain (UCLouvain)": "UCLouvain",
    "Rheinische Friedrich-Wilhelms-Universität Bonn": "University of Bonn",
    "Universitat Autònoma de Barcelona": "Autonomous University of Barcelona",
    "Hamad Bin Khalifa University (HBKU)": "Hamad Bin Khalifa University",
    "Universidad de los Andes - Colombia": "University of the Andes, Colombia",
    "École Normale Supérieure de Lyon": "École normale supérieure de Lyon",
    "University of Sharjah": "University of Sharjah",
    "Xi’an Jiaotong University": "Xi'an Jiaotong University",
    "University of Notre Dame": "University of Notre Dame",
    "North Carolina State University": "North Carolina State University",
    "York University": "York University",
    "Indian Institute of Technology Guwahati (IITG)": "IIT Guwahati",
    "National University of Sciences & Technology (NUST) Islamabad": "National University of Sciences and Technology (Pakistan)",
    "The Education University of Hong Kong": "Education University of Hong Kong",
    "Graz University of Technology": "Graz University of Technology",
    "Central Queensland University (CQUniversity Australia)": "CQUniversity",
    "Tampere University": "Tampere University",
    "National Sun Yat-sen University (NSYSU)": "National Sun Yat-sen University",
    "Umea University": "Umeå University",
    "Shanghai University": "Shanghai University",
    "Universitat de Valencia": "University of Valencia",
    "Stony Brook University, State University of New York": "Stony Brook University",
    "University of Electronic Science and Technology of China": "University of Electronic Science and Technology of China",
    "Washington State University": "Washington State University",
    "Universiti Tenaga Nasional (UNITEN)": "Universiti Tenaga Nasional",
    "Northumbria University QAHE- London campus": "Northumbria University",
    "Universidad de Santiago de Chile (USACH)": "University of Santiago, Chile",
    "Zhejiang University of Technology": "Zhejiang University of Technology",
    "University of Siena": "University of Siena",
    "Birla Institute of Technology and Science, Pilani": "Birla Institute of Technology and Science, Pilani",
    "Lingnan University, Hong Kong": "Lingnan University (Hong Kong)",
    "University of Brescia": "University of Brescia",
    "Zhengzhou University": "Zhengzhou University",
    "Indian Institute of Technology Hyderabad (IITH)": "IIT Hyderabad",
    "Zayed University": "Zayed University",
    "Technische Universität Bergakademie Freiberg": "Freiberg University of Mining and Technology",
    "Eötvös Loránd University": "Eötvös Loránd University",
    "American University of Ras Al Khaimah": "American University of Ras Al Khaimah",
    "American University of the Middle East": "American University of the Middle East",
    "Universidad de Concepción": "University of Concepción",
    "East China University of Science and Technology": "East China University of Science and Technology",
    "Prince Sattam Bin Abdulaziz University": "Prince Sattam bin Abdulaziz University",
    "University of New Brunswick": "University of New Brunswick",
    "Université de Lille": "University of Lille",
    "Victoria University": "Victoria University, Melbourne",
    "Institut National Polytechnique de Toulouse": "Institut national polytechnique de Toulouse",
    "Applied Science University - Bahrain": "Applied Science University (Bahrain)",
    "University of Hawaiʻi at Mānoa": "University of Hawaiʻi at Mānoa",
    "China Medical University": "China Medical University (Taiwan)",
    "Universidad Austral": "Austral University",
    "Lincoln University College": "Lincoln University College",
    "Oregon State University": "Oregon State University",
    "Soochow University": "Soochow University (Suzhou)",
    "Lanzhou University": "Lanzhou University",
    "Shiraz University": "Shiraz University",
    "Ton Duc Thang University": "Ton Duc Thang University",
    "University of Namur": "University of Namur",
    "Viet Nam National University Ho Chi Minh City (VNU-HCM)": "Vietnam National University, Ho Chi Minh City",
    "Australian Catholic University": "Australian Catholic University",
    "Manipal Academy of Higher Education, Manipal, Karnataka, India": "Manipal Academy of Higher Education",
    "Pontificia Universidad Católica de Valparaíso": "Pontifical Catholic University of Valparaíso",
    "The New School, New York City and Paris": "The New School",
    "University of Seoul": "University of Seoul",
    "University of Wroclaw": "University of Wrocław",
    "Dhofar University": "Dhofar University",
    "Khon Kaen University": "Khon Kaen University",
    "Universidad Europea": "European University of Madrid",
    "Nanjing Normal University": "Nanjing Normal University",
    "Universita' degli Studi di Ferrara": "University of Ferrara",
    "Universitat Internacional de Catalunya": "International University of Catalonia",
    "University of Nizwa": "University of Nizwa",
    "Université Paris-Est Créteil Val de Marne": "Paris-East Créteil University",
    "Buketov Karaganda National Research University": "Karaganda Buketov University",
    "Southwest University": "Southwest University",
    "Universidad Nacional Mayor de San Marcos": "National University of San Marcos",
    "Universidad de Córdoba": "University of Córdoba (Spain)",
    "Wuhan University of Technology": "Wuhan University of Technology",
}

TUITION_NOTE_TEXT = " (taxminiy — aniq narxni rasmiy saytda tekshiring)"
_BW_TUITION = "€1 500/semestr (≈€3 000/yil) — Baden-Vyurtemberg EI dan tashqari talabalar uchun to'lov + semestr badali."
_NORWAY_TUITION = "2023-yil kuzidan Yevropa Ittifoqi/EEA dan tashqari talabalar uchun o'qish pullik (narx dasturga bog'liq) + semestr badali (~NOK {fee})."

# Hand-checked corrections. Applied every time the output file is written, so
# re-running generation / --refetch-overrides / --refresh-types can't undo them.
MANUAL_FIXES: dict[str, dict[str, Any]] = {
    # Gemini said Norway is free; non-EU/EEA students pay since autumn 2023.
    "University of Oslo": {"tuition": _NORWAY_TUITION.format(fee=700) + TUITION_NOTE_TEXT},
    "University of Bergen": {"tuition": _NORWAY_TUITION.format(fee=600) + TUITION_NOTE_TEXT},
    "KIT, Karlsruhe Institute of Technology": {"tuition": _BW_TUITION + TUITION_NOTE_TEXT},
    "Albert-Ludwigs-Universitaet Freiburg": {"tuition": _BW_TUITION + TUITION_NOTE_TEXT},
    "Universität Stuttgart": {"tuition": _BW_TUITION + TUITION_NOTE_TEXT},
    # Wikidata founding year missing or wrong.
    "Xi’an Jiaotong University": {"founded": 1896},
    "Washington State University": {"founded": 1890},
    # Public/private where Wikidata is silent and Gemini was wrong or unstable.
    "Chalmers University of Technology": {"type": "Xususiy"},  # private foundation university
    "Concordia University": {"type": "Davlat"},
    "University of Sharjah": {"type": None},  # sources disagree: show no badge
    "University of Siena": {"type": "Davlat"},
    "University of Brescia": {"type": "Davlat"},
    "American University of the Middle East": {"type": "Xususiy"},
    "Applied Science University - Bahrain": {"type": "Xususiy"},
    "Al Ain University": {"type": "Xususiy"},
    "Lincoln University College": {"type": "Xususiy", "website": "https://www.lincoln.edu.my"},
    # Official sites missing on Wikidata.
    "Université de Montpellier": {"website": "https://www.umontpellier.fr"},
    "Universidad Austral": {"website": "https://www.austral.edu.ar"},
    "American University of Ras Al Khaimah": {"website": "https://aurak.ac.ae"},
    "SEGi UNIVERSITY": {"website": "https://www.segi.edu.my"},
    "Université de Rennes": {"website": "https://www.univ-rennes.fr"},
    "Buketov Karaganda National Research University": {"website": "https://buketov.edu.kz"},
    "Dhofar University": {
        "website": "https://www.du.edu.om"
    },  # resolves; not reachable from our server
    "Technische Universität Braunschweig": {"website": "https://www.tu-braunschweig.de"},
    "Kazakh National Agrarian Research University (KazNARU)": {
        "website": "https://kaznaru.edu.kz"
    },  # resolves; not reachable from our server
    # Gemini type lookup hit the quota (429); well-known status set by hand.
    "Viet Nam National University Ho Chi Minh City (VNU-HCM)": {"type": "Davlat"},
    "University of Seoul": {"type": "Davlat"},  # run by the Seoul city government
    "Khon Kaen University": {"type": "Davlat"},
    "Manipal Academy of Higher Education, Manipal, Karnataka, India": {"type": "Xususiy"},
    "Pontificia Universidad Católica de Valparaíso": {"type": "Xususiy"},
}


def save(entries: list[dict[str, Any]]) -> None:
    """Write the output file (rank order) with MANUAL_FIXES applied."""
    for u in entries:
        u.update(MANUAL_FIXES.get(u["name"], {}))
    ordered = sorted(entries, key=lambda u: (u["qs_rank"] or 10**6, u["name"]))
    # Write-then-rename: killing the run mid-save can't leave a truncated file.
    tmp = OUT_JSON.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(OUT_JSON)


TUITION_NOTE = TUITION_NOTE_TEXT


def log(msg: str) -> None:
    print(f"[gen_details] {msg}", flush=True)


# ---------------------------------------------------------------- Wikimedia


async def _get(client: httpx.AsyncClient, url: str, **params: Any) -> dict[str, Any]:
    for attempt in range(4):
        try:
            r = await client.get(url, params={"format": "json", **params})
            if r.status_code == 429:
                await asyncio.sleep(5 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except (httpx.HTTPError, ValueError):
            if attempt == 3:
                raise
            await asyncio.sleep(2 * (attempt + 1))
    return {}


def _search_name(name: str) -> str:
    # "King Abdulaziz University (KAU)" → "King Abdulaziz University"
    return re.sub(r"\s*\([^)]*\)\s*", " ", name).strip()


async def wikimedia_facts(client: httpx.AsyncClient, name: str) -> dict[str, Any]:
    """Wikipedia title + Wikidata facts + Commons photos. Missing pieces stay None/[]."""
    facts: dict[str, Any] = {
        "wiki_title": None,
        "website": None,
        "founded": None,
        "type": None,
        "images": [],
        "city": None,
    }
    title = WIKI_TITLE_OVERRIDES.get(name)
    if title is None:
        q = _search_name(name)
        res = await _get(
            client, WIKI_API, action="query", list="search", srsearch=f"{q} university", srlimit=1
        )
        hits = res.get("query", {}).get("search", [])
        if not hits:
            return facts
        title = hits[0]["title"]
    facts["wiki_title"] = title

    pp = await _get(client, WIKI_API, action="query", prop="pageprops", titles=title, redirects=1)
    page = next(iter(pp.get("query", {}).get("pages", {}).values()), {})
    qid = page.get("pageprops", {}).get("wikibase_item")
    if not qid:
        return facts

    wd = await _get(client, WIKIDATA_API, action="wbgetentities", ids=qid, props="claims")
    claims = wd.get("entities", {}).get(qid, {}).get("claims", {})

    def values(prop: str) -> list[Any]:
        out = []
        for c in claims.get(prop, []):
            if c.get("rank") == "deprecated":
                continue
            v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
            if v is not None:
                out.append(v)
        return out

    sites = [v for v in values("P856") if isinstance(v, str) and v.startswith("http")]
    facts["website"] = sites[0] if sites else None

    for v in values("P571"):
        m = re.match(r"[+-](\d{4})", v.get("time", "")) if isinstance(v, dict) else None
        if m:
            facts["founded"] = int(m.group(1))
            break

    facts["type"] = type_from_kinds({v.get("id") for v in values("P31") if isinstance(v, dict)})

    # Photos: the item's own image first, then its Commons category.
    images: list[str] = [v for v in values("P18") if isinstance(v, str)]
    cats = [v for v in values("P373") if isinstance(v, str)]
    if cats:
        cm = await _get(
            client,
            COMMONS_API,
            action="query",
            list="categorymembers",
            cmtitle=f"Category:{cats[0]}",
            cmtype="file",
            cmlimit=50,
        )
        images += [
            m["title"].removeprefix("File:") for m in cm.get("query", {}).get("categorymembers", [])
        ]
    facts["images"] = pick_images(
        images, name, own_image=len([v for v in values("P18") if isinstance(v, str)])
    )
    return facts


def type_from_kinds(kinds: set[str]) -> str | None:
    """Public/private from Wikidata "instance of"; None when absent or contradictory."""
    public, private = bool(kinds & PUBLIC_QIDS), bool(kinds & PRIVATE_QIDS)
    if public == private:
        return None
    return "Davlat" if public else "Xususiy"


def pick_images(files: list[str], uni_name: str, own_image: int) -> list[str]:
    """Up to 4 JPEG campus photos: the Wikidata image(s), then category files
    that look like buildings/grounds or name the university. Others are dropped."""
    tokens = {
        t
        for t in re.findall(r"[a-z]{4,}", _search_name(uni_name).lower())
        if t not in GENERIC_NAME_WORDS
    }
    seen: set[str] = set()
    scored: list[tuple[int, int, str]] = []
    for i, f in enumerate(files):
        if f in seen or not f.lower().endswith((".jpg", ".jpeg")) or IMAGE_SKIP.search(f):
            continue
        seen.add(f)
        low = f.lower()
        score = (
            3
            if i < own_image
            else (2 if IMAGE_PREFER.search(f) else 0) + (1 if any(t in low for t in tokens) else 0)
        )
        if score:
            scored.append((-score, i, f))
    ranked = [(s, f) for s, _, f in sorted(scored)]
    # Name-only matches (score 1) are often people or documents: use them only to reach 2 photos.
    strong = [f for s, f in ranked if s <= -2][:4]
    weak = [f for s, f in ranked if s == -1][: max(0, 2 - len(strong))]
    return strong + weak


# ---------------------------------------------------------------- Gemini

SCHEMA = {
    "type": "object",
    "properties": {
        "city": {
            "type": "string",
            "description": "Shahar nomi o'zbekcha (lotin), masalan 'Gent', 'Bazel'",
        },
        "type": {"type": "string", "enum": ["Davlat", "Xususiy"]},
        "description": {"type": "string"},
        "famous_for": {"type": "string"},
        "fields": {"type": "string"},
        "admission_specific": {"type": "string"},
        "language_requirements": {"type": "string"},
        "tuition": {"type": "string"},
        "financial_aid": {"type": "string"},
        "international_opportunities": {"type": "string"},
    },
    "required": [
        "city",
        "type",
        "description",
        "famous_for",
        "fields",
        "admission_specific",
        "language_requirements",
        "tuition",
        "financial_aid",
        "international_opportunities",
    ],
}

SYSTEM = """Sen O'zbekistonlik abituriyentlar uchun xorijiy universitetlar haqida qisqa, aniq ma'lumot yozuvchi qabul maslahatchisisan.
Faqat o'zbek tilida (lotin yozuvida) yoz. Uslub: qisqa, faktga asoslangan, reklama ohangisiz.
Qoidalar:
- Ishonching komil bo'lmagan aniq raqam, sana yoki stipendiya nomini O'YLAB TOPMA. Bilmasang umumiyroq yoz.
- Narx va ballarni oraliq sifatida ber (masalan "IELTS 6.5 (har bo'limdan 6.0)", "€4 000–8 500/yil").
- Stipendiyalarni faqat haqiqatan mavjud bo'lsa nomi bilan ayt; aks holda "universitet va davlat grantlari" kabi umumiy yoz.
- Deadline sanalarini yozma."""

FIELD_GUIDE = """Maydonlar:
- city: shahar (o'zbekcha).
- type: "Davlat" (davlat/milliy universitet) yoki "Xususiy".
- description: 2–3 jumlali umumiy tavsif (qachon, qayerda, nimasi bilan muhim).
- famous_for: 1–2 jumla — nimasi bilan mashhur (kuchli yo'nalishlar, mashhur bitiruvchilar yoki kashfiyotlar).
- fields: eng kuchli 4–6 yo'nalish vergul bilan.
- admission_specific: shu universitetga xos qabul talablari (1–2 jumla; masalan SAT/IB, Foundation, imtihon).
- language_requirements: IELTS/TOEFL (va kerak bo'lsa mahalliy til) talablari bir qatorda.
- tuition: xalqaro bakalavr talabalari uchun yillik o'qish narxi oralig'i, mahalliy valyutada (+ taxminan USD).
- financial_aid: xalqaro talabalar uchun grant/stipendiyalar.
- international_opportunities: o'qish paytida ishlash qoidalari va bitirgandan keyingi ish vizasi (shu davlat uchun)."""


def example_block(examples: list[dict[str, Any]]) -> str:
    keep = (
        "name",
        "famous_for",
        "admission_requirements",
        "language_requirements",
        "financial_aid",
        "international_opportunities",
    )
    return json.dumps([{k: e.get(k) for k in keep} for e in examples], ensure_ascii=False, indent=1)


async def generate_text(gemini, row: University, examples: list[dict[str, Any]]) -> dict[str, Any]:
    prompt = (
        f"Universitet: {row.name}\nDavlat: {row.country}\nQS reyting: {row.qs_rank}\n\n"
        f"Uslub namunasi (boshqa universitetlar, shu formatda yoz):\n{example_block(examples)}\n\n"
        f"{FIELD_GUIDE}\n\nJSON qaytar."
    )
    return await gemini.generate_json(
        prompt=prompt,
        schema=SCHEMA,
        system_instruction=SYSTEM,
        temperature=0.3,
        max_output_tokens=2048,
    )


# ---------------------------------------------------------------- main


def load_top100_refs() -> tuple[dict[str, str], dict[str, list[dict[str, Any]]]]:
    """English country → generic 'Umumiy (…)' admission paragraph, and style examples per country."""
    generic: dict[str, str] = {}
    examples: dict[str, list[dict[str, Any]]] = {}
    for u in json.loads(TOP100_JSON.read_text(encoding="utf-8")):
        country, _ = to_english(u.get("country"))
        examples.setdefault(country, []).append(u)
        text = u.get("admission_requirements") or ""
        m = re.search(r"\n\n(Umumiy \([^)]*\):.*)$", text, re.S)
        if m and country not in generic:
            generic[country] = m.group(1).strip()
    return generic, examples


async def refetch_overrides() -> int:
    """Re-pull Wikimedia facts for WIKI_TITLE_OVERRIDES entries, keeping the generated text."""
    done = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    async with httpx.AsyncClient(headers=UA, timeout=30, follow_redirects=True) as client:
        for u in done:
            # Only entries still pointing at the wrong article: re-pulling fixed
            # ones again would just churn (and once overwrote hand fixes).
            if (
                u["name"] not in WIKI_TITLE_OVERRIDES
                or u.get("wiki_title") == WIKI_TITLE_OVERRIDES[u["name"]]
            ):
                continue
            f = await wikimedia_facts(client, u["name"])
            u.update(wiki_title=f["wiki_title"], website=f["website"], images=f["images"])
            # The old values came from the wrong article: never keep its founding year
            # or type (that turned Siena/Brescia private). --refresh-types refills a gap.
            u["founded"] = f["founded"]
            u["type"] = f["type"]
            log(
                f"refetched {u['name']} → {f['wiki_title']!r} site={f['website']} founded={u['founded']} imgs={len(f['images'])}"
            )
    save(done)
    return 0


TYPE_SCHEMA = {
    "type": "object",
    "properties": {"type": {"type": "string", "enum": ["Davlat", "Xususiy"]}},
    "required": ["type"],
}


async def ask_type(name: str) -> str | None:
    """Narrow fallback: is this university public (state-funded) or private?"""
    try:
        res = await get_gemini_client().generate_json(
            prompt=f"Is '{name}' a public (state/national) or a private university? "
            "Answer 'Davlat' for public, 'Xususiy' for private.",
            schema=TYPE_SCHEMA,
            temperature=0,
            max_output_tokens=50,
        )
    except Exception as exc:
        log(f"type lookup failed for {name}: {exc!r}"[:200])
        return None
    return res.get("type") if res.get("type") in ("Davlat", "Xususiy") else None


async def refresh_types(min_rank: int = 0) -> int:
    """Re-derive `type` for every entry from Wikidata (via its reviewed wiki_title).
    Prints entries Wikidata can't decide so they can be set by hand."""
    done = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    unknown = []
    async with httpx.AsyncClient(headers=UA, timeout=30, follow_redirects=True) as client:
        checked = 0
        for u in done:
            if (u.get("qs_rank") or 0) < min_rank:
                continue
            kind = None
            if u.get("wiki_title"):
                try:
                    pp = await _get(
                        client,
                        WIKI_API,
                        action="query",
                        prop="pageprops",
                        titles=u["wiki_title"],
                        redirects=1,
                    )
                    page = next(iter(pp.get("query", {}).get("pages", {}).values()), {})
                    qid = page.get("pageprops", {}).get("wikibase_item")
                    if qid:
                        wd = await _get(
                            client, WIKIDATA_API, action="wbgetentities", ids=qid, props="claims"
                        )
                        claims = (
                            wd.get("entities", {}).get(qid, {}).get("claims", {}).get("P31", [])
                        )
                        kind = type_from_kinds(
                            {
                                c.get("mainsnak", {})
                                .get("datavalue", {})
                                .get("value", {})
                                .get("id")
                                for c in claims
                            }
                        )
                except Exception as exc:
                    # One flaky lookup used to crash the run and lose every change.
                    log(f"wikidata lookup failed for {u['name']}, skipped: {exc!r}"[:200])
                    continue
            if kind is None:
                unknown.append(u["name"])
                # Gemini's answer isn't stable between runs: only fill a missing type,
                # never overwrite one (it flipped hand-checked values before).
                if not u.get("type"):
                    kind = await ask_type(u["name"])
            if kind and kind != u.get("type"):
                log(f"type {u['name']}: {u.get('type')} → {kind}")
                u["type"] = kind
            checked += 1
            if checked % 25 == 0:
                save(done)  # keep progress if the run is interrupted
    save(done)
    log(
        f"undecided by Wikidata ({len(unknown)}), kept existing or asked Gemini: "
        + "; ".join(f"{n}={next(x['type'] for x in done if x['name'] == n)}" for n in unknown)
    )
    return 0


async def main(
    limit: int, concurrency: int, delay: float = 0.0, retries: int = 3, retry_wait: float = 10.0
) -> int:
    generic, examples_by_country = load_top100_refs()
    default_examples = (
        examples_by_country.get("USA", [])[:1] + examples_by_country.get("United Kingdom", [])[:1]
    )

    done: dict[str, dict[str, Any]] = {}
    if OUT_JSON.exists():
        done = {u["name"]: u for u in json.loads(OUT_JSON.read_text(encoding="utf-8"))}

    async with AsyncSessionLocal() as session:
        rows = (
            (
                await session.execute(
                    select(University)
                    .where(
                        University.qs_rank.is_not(None),
                        and_(
                            University.famous_for.is_(None),
                            University.admission_requirements.is_(None),
                        ),
                    )
                    .order_by(University.qs_rank, University.id)
                )
            )
            .scalars()
            .all()
        )
    await engine.dispose()
    # Skip rows already generated (in the file but not yet applied to the DB)
    # BEFORE applying the limit, so each --limit batch makes progress.
    pending = [r for r in rows if r.name not in done]
    targets = pending[:limit]
    if not targets:
        log(
            f"nothing to generate: {len(rows)} rows without details, all already in {OUT_JSON.name}"
        )
        return 0
    log(
        f"targets: {len(targets)} of {len(pending)} pending (ranks {targets[0].qs_rank}–{targets[-1].qs_rank})"
    )

    gemini = get_gemini_client()
    sem = asyncio.Semaphore(concurrency)
    lock = asyncio.Lock()
    failed: list[str] = []

    async def one(client: httpx.AsyncClient, row: University) -> None:
        async with sem:
            # The Gemini client already backs off on 429/503 per call; this outer
            # retry covers a call that still fails (wait 10s, 20s, 30s …).
            for attempt in range(1, retries + 2):
                try:
                    facts = await wikimedia_facts(client, row.name)
                    ex = (examples_by_country.get(row.country) or [])[:2] or default_examples
                    text = await generate_text(gemini, row, ex)
                    break
                except Exception as exc:
                    if attempt > retries:
                        failed.append(row.name)
                        log(
                            f"FAILED {row.qs_rank} {row.name} after {attempt} attempts: {exc!r}"[
                                :300
                            ]
                        )
                        return
                    wait = retry_wait * attempt
                    log(f"retry {attempt}/{retries} for {row.name} in {wait:.0f}s: {exc!r}"[:200])
                    await asyncio.sleep(wait)
            if delay:
                await asyncio.sleep(delay)  # pace requests to stay under the rate limit
        admission = (text.get("admission_specific") or "").strip()
        if generic.get(row.country):
            admission = f"{admission}\n\n{generic[row.country]}".strip()
        tuition = (text.get("tuition") or "").strip()
        entry = {
            "name": row.name,
            "qs_rank": row.qs_rank,
            "wiki_title": facts["wiki_title"],  # for review only; not stored
            "city": (text.get("city") or "").strip() or None,
            "founded": facts["founded"],
            "type": facts["type"]
            or (text.get("type") if text.get("type") in ("Davlat", "Xususiy") else None),
            "description": (text.get("description") or "").strip() or None,
            "famous_for": (text.get("famous_for") or "").strip() or None,
            "fields": (text.get("fields") or "").strip() or None,
            "admission_requirements": admission or None,
            "language_requirements": (text.get("language_requirements") or "").strip() or None,
            "tuition": f"{tuition}{TUITION_NOTE}" if tuition else None,
            "financial_aid": (text.get("financial_aid") or "").strip() or None,
            "international_opportunities": (text.get("international_opportunities") or "").strip()
            or None,
            "website": facts["website"],
            "images": facts["images"],
        }
        async with lock:
            done[row.name] = entry
            save(list(done.values()))
        log(
            f"ok {row.qs_rank:>4} {row.name} → wiki={facts['wiki_title']!r} site={bool(facts['website'])} imgs={len(facts['images'])}"
        )

    async with httpx.AsyncClient(headers=UA, timeout=30, follow_redirects=True) as client:
        await asyncio.gather(*(one(client, r) for r in targets))

    log(f"DONE: {len(done)} entries in {OUT_JSON.name}; failed: {len(failed)} {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument(
        "--delay",
        type=float,
        default=0.0,
        help="seconds to wait after each university (use with --concurrency 1)",
    )
    ap.add_argument(
        "--retries", type=int, default=3, help="extra attempts per university after a failure"
    )
    ap.add_argument(
        "--retry-wait", type=float, default=10.0, help="base wait before a retry (grows linearly)"
    )
    ap.add_argument(
        "--refetch-overrides",
        action="store_true",
        help="only re-pull facts for WIKI_TITLE_OVERRIDES",
    )
    ap.add_argument(
        "--refresh-types", action="store_true", help="only re-derive public/private from Wikidata"
    )
    ap.add_argument(
        "--min-rank",
        type=int,
        default=0,
        help="with --refresh-types: only entries at this QS rank or lower",
    )
    args = ap.parse_args()
    if args.refetch_overrides:
        sys.exit(asyncio.run(refetch_overrides()))
    if args.refresh_types:
        sys.exit(asyncio.run(refresh_types(args.min_rank)))
    sys.exit(
        asyncio.run(main(args.limit, args.concurrency, args.delay, args.retries, args.retry_wait))
    )
