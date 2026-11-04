"""Parse QS 2027 Top 1000 from .docx and export to JSON."""

import contextlib
import json
from pathlib import Path

from docx import Document

# Path to the .docx file
DOCX_PATH = Path(__file__).parent / "QS_2027_Top1000.docx"
JSON_PATH = Path(__file__).parent / "qs_top1000.json"


def parse_docx() -> list[dict]:
    """Extract universities from the .docx tables."""
    doc = Document(DOCX_PATH)
    universities = []

    for table in doc.tables:
        for row in table.rows[1:]:  # skip header
            cells = [cell.text.strip() for cell in row.cells]
            if len(cells) < 4:
                continue
            # Format: № | QS o'rni | Universitet nomi | Davlat
            qs_rank_str = cells[1].strip()
            name = cells[2].strip()
            country = cells[3].strip()

            if not name or not country:
                continue

            # Parse QS rank (handle "=2", "701-710" etc.)
            qs_rank = None
            qs_rank_str = qs_rank_str.replace("=", "").strip()
            if "-" in qs_rank_str:
                with contextlib.suppress(ValueError):
                    qs_rank = int(qs_rank_str.split("-")[0])
            else:
                with contextlib.suppress(ValueError):
                    qs_rank = int(qs_rank_str)

            universities.append(
                {
                    "qs_rank": qs_rank,
                    "name": name,
                    "country": country,
                }
            )

    return universities


if __name__ == "__main__":
    unis = parse_docx()
    # Deduplicate by name
    seen = set()
    unique = []
    for u in unis:
        if u["name"] not in seen:
            seen.add(u["name"])
            unique.append(u)

    JSON_PATH.write_text(
        json.dumps(unique, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
