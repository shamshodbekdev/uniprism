"""Parse QS Top 100 .xlsx to JSON with all fields and real image names."""

import contextlib
import json
from pathlib import Path

import openpyxl

XLSX_PATH = Path(__file__).parent / "QS_2027_Top100_Universitetlar.xlsx"
JSON_PATH = Path(__file__).parent / "qs_top100_full.json"


def _to_int(value):
    if value is None:
        return None
    with contextlib.suppress(ValueError, TypeError):
        return int(str(value).replace("=", "").strip().split("-")[0])
    return None


def _parse_universities(wb) -> list[dict]:
    ws = wb["Universitetlar"]
    headers = [cell.value for cell in ws[1]]
    headers = [h for h in headers if h]

    universities = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[1]:
            continue

        data = {}
        for i, header in enumerate(headers):
            if i < len(row):
                data[header] = row[i]

        universities.append(
            {
                "qs_rank": _to_int(data.get("QS 2027")),
                "name": data.get("Universitet"),
                "country": data.get("Davlat"),
                "city": data.get("Shahar"),
                "founded": _to_int(data.get("Tashkil topgan")),
                "type": data.get("Turi"),
                "fields": data.get("Yo'nalishlar (sohalar)"),
                "famous_for": data.get("Nima bilan mashhur / ixtisoslashuvi"),
                "admission_requirements": data.get("Qabul talablari"),
                "language_requirements": data.get("Til talabi"),
                "tuition": data.get("O'qish narxi (xalqaro, taxminiy)"),
                "financial_aid": data.get("Grant va moliyaviy yordam"),
                "international_opportunities": data.get(
                    "Xalqaro talabalar uchun imkoniyatlar (ishlash, viza)"
                ),
                "additional": data.get("Qo'shimcha imkoniyatlar"),
                "website": data.get("Rasmiy sayt"),
                "images": [],
            }
        )

    return universities


def _parse_images(wb) -> dict[str, list[str]]:
    """Parse 'Rasm manbalari' sheet → {university_name: [file1, file2, ...]}."""
    ws = wb["Rasm manbalari"]
    [cell.value for cell in ws[1]]

    images_map: dict[str, list[str]] = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[1]:
            continue
        # Columns: QS 2027 | Universitet | Rasm | Fayl nomi | Rasm sahifasi
        name = row[1]
        filename = row[3] if len(row) > 3 else None
        if not name or not filename:
            continue
        images_map.setdefault(name, []).append(filename)

    return images_map


if __name__ == "__main__":
    wb = openpyxl.load_workbook(XLSX_PATH, data_only=True)

    universities = _parse_universities(wb)
    images_map = _parse_images(wb)

    # Attach images
    for u in universities:
        u["images"] = images_map.get(u["name"], [])

    # Deduplicate
    seen = set()
    unique = []
    for u in universities:
        if u["name"] and u["name"] not in seen:
            seen.add(u["name"])
            unique.append(u)

    JSON_PATH.write_text(
        json.dumps(unique, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Parsed {len(unique)} universities → {JSON_PATH}")  # noqa: T201
