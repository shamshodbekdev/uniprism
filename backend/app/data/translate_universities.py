"""Translate qs_top100_full.json fields to English (with rate limiting)."""

import json
import time
from pathlib import Path

from deep_translator import GoogleTranslator

DATA_DIR = Path(__file__).parent
INPUT_JSON = DATA_DIR / "qs_top100_full.json"
OUTPUT_JSON = DATA_DIR / "qs_top100_en.json"

FIELDS_TO_TRANSLATE = [
    "fields",
    "famous_for",
    "admission_requirements",
    "language_requirements",
    "tuition",
    "financial_aid",
    "international_opportunities",
    "additional",
    "city",
    "type",
]

COUNTRY_MAP = {
    "AQSh": "USA",
    "Buyuk Britaniya": "UK",
    "Shveytsariya": "Switzerland",
    "Gonkong": "Hong Kong",
    "Xitoy": "China",
    "Yaponiya": "Japan",
    "Janubiy Koreya": "South Korea",
    "Singapur": "Singapore",
    "Avstraliya": "Australia",
    "Kanada": "Canada",
    "Germaniya": "Germany",
    "Fransiya": "France",
    "Niderlandiya": "Netherlands",
    "Italiya": "Italy",
    "Ispaniya": "Spain",
    "Shvetsiya": "Sweden",
    "Daniya": "Denmark",
    "Norvegiya": "Norway",
    "Finlandiya": "Finland",
    "Belgiya": "Belgium",
    "Avstriya": "Austria",
    "Irlandiya": "Ireland",
    "Yangi Zelandiya": "New Zealand",
    "Malayziya": "Malaysia",
    "Tailand": "Thailand",
    "Indoneziya": "Indonesia",
    "Filippin": "Philippines",
    "Hindiston": "India",
    "Pokiston": "Pakistan",
    "Bangladesh": "Bangladesh",
    "Saudiya Arabistoni": "Saudi Arabia",
    "BAA": "UAE",
    "Qatar": "Qatar",
    "Iordaniya": "Jordan",
    "Livan": "Lebanon",
    "Misr": "Egypt",
    "Janubiy Afrika": "South Africa",
    "Braziliya": "Brazil",
    "Meksika": "Mexico",
    "Argentina": "Argentina",
    "Chili": "Chile",
    "Kolumbiya": "Colombia",
    "Peru": "Peru",
    "Rossiya": "Russia",
    "Polsha": "Poland",
    "Chexiya": "Czech Republic",
    "Vengriya": "Hungary",
    "Gretsiya": "Greece",
    "Portugaliya": "Portugal",
    "Turkiya": "Turkey",
    "Eron": "Iran",
    "Isroil": "Israel",
    "Tayvan": "Taiwan",
    "Makao": "Macau",
    "Kipr": "Cyprus",
    "Ummon": "Oman",
    "Quvayt": "Kuwait",
    "Bahrayn": "Bahrain",
    "Bruney": "Brunei",
    "Ozarbayjon": "Azerbaijan",
    "Qozog'iston": "Kazakhstan",
    "Ukraina": "Ukraine",
    "Belarus": "Belarus",
    "Litva": "Lithuania",
    "Latviya": "Latvia",
    "Estoniya": "Estonia",
    "Sloveniya": "Slovenia",
    "Slovakiya": "Slovakia",
    "Xorvatiya": "Croatia",
    "Ruminiya": "Romania",
    "Bolgariya": "Bulgaria",
    "Serbiya": "Serbia",
    "Islandiya": "Iceland",
    "Lyuksemburg": "Luxembourg",
    "Kosta-Rika": "Costa Rica",
    "Kuba": "Cuba",
    "Urugvay": "Uruguay",
    "Venesuela": "Venezuela",
    "Ekvador": "Ecuador",
    "Boliviya": "Bolivia",
    "Paragvay": "Paraguay",
    "Panama": "Panama",
    "Gvatemala": "Guatemala",
    "Dominikan Respublikasi": "Dominican Republic",
    "Shimoliy Kipr": "Northern Cyprus",
    "Falastin": "Palestine",
    "Iraq": "Iraq",
    "Afg'oniston": "Afghanistan",
    "Shri-Lanka": "Sri Lanka",
    "Nepal": "Nepal",
    "Myanma": "Myanmar",
    "Kambodja": "Cambodia",
    "Vyetnam": "Vietnam",
    "Laos": "Laos",
    "Mongoliya": "Mongolia",
    "Efiopiya": "Ethiopia",
    "Gana": "Ghana",
    "Keniya": "Kenya",
    "Nigeriya": "Nigeria",
    "Tanzaniya": "Tanzania",
    "Uganda": "Uganda",
    "Zambiya": "Zambia",
    "Zimbabve": "Zimbabwe",
}

translator = GoogleTranslator(source="auto", target="en")


def translate_text(text: str | None, retries: int = 3) -> str | None:
    if not text or not isinstance(text, str):
        return text
    text = text.strip()
    if not text:
        return text
    for attempt in range(retries):
        try:
            result = translator.translate(text)
            time.sleep(0.3)  # 0.3s = ~3 requests/sec (safe)
            return result
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(2)  # Wait 2s and retry
            else:
                print(f"  ⚠ Failed: {e}")  # noqa: T201
                return text


def main() -> None:
    universities = json.loads(INPUT_JSON.read_text(encoding="utf-8"))
    print(f"Translating {len(universities)} universities...")  # noqa: T201

    translated = []
    for i, uni in enumerate(universities, 1):
        new_uni = dict(uni)

        # Country
        if uni.get("country"):
            new_uni["country"] = COUNTRY_MAP.get(uni["country"], uni["country"])

        # Translate fields
        for field in FIELDS_TO_TRANSLATE:
            if uni.get(field):
                new_uni[field] = translate_text(uni[field])

        translated.append(new_uni)
        print(f"[{i}/{len(universities)}] {uni['name']}")  # noqa: T201

    OUTPUT_JSON.write_text(
        json.dumps(translated, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Done → {OUTPUT_JSON}")  # noqa: T201


if __name__ == "__main__":
    main()
