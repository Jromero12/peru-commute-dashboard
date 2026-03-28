from __future__ import annotations

import argparse
import logging
import re
from pathlib import Path

import pandas as pd

from src.utils.pdf_extract import extract_pdf_lines


LOGGER = logging.getLogger(__name__)

DEFAULT_PDF_PATH = Path(
    r"C:\Users\Juan Romero\OneDrive\Documentos\Beto\Proyectos_codex\enut-commute-peru\data\raw\enut_2024\06_CUADERNILLO_CAUTAL_ENUT_2024.pdf"
)
OUTPUT_XLSX = Path("outputs/tables/maestro_cautal_enut2024.xlsx")

SECTION_RE = re.compile(r"^([A-Z])\s+(.+)$")
CODE_TITLE_RE = re.compile(r"^(\d{1,4})\s+(.+)$")
CODE_ONLY_RE = re.compile(r"^(\d{1,4})$")

HEADER_PREFIXES = (
    "CLASIFICACION DE ACTIVIDADES DE USO DEL TIEMPO",
    "Secciones, grandes divisiones, divisiones, grupos",
)

TRANSPORT_KEYWORDS = ("traslad", "transpor", "desplaz", "viaje", "traslado")


def code_level(code: str) -> str:
    if len(code) == 1:
        return "1digit"
    if len(code) == 2:
        return "2digit"
    if len(code) == 3:
        return "3digit"
    if len(code) == 4:
        return "4digit"
    return "unknown"


def is_header_line(line: str) -> bool:
    return any(line.startswith(prefix) for prefix in HEADER_PREFIXES)


def is_transport_candidate(text: str) -> bool:
    lowered = text.lower()
    return any(keyword in lowered for keyword in TRANSPORT_KEYWORDS)


def parse_cautal_lines(lines: list[str]) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []

    current_section = ""
    current_section_title = ""
    current_record: dict[str, object] | None = None

    def flush_current() -> None:
        nonlocal current_record
        if current_record is None:
            return
        desc_lines = current_record.pop("_desc_lines", [])
        current_record["description"] = " ".join(desc_lines).strip()
        records.append(current_record)
        current_record = None

    idx = 0
    while idx < len(lines):
        line = lines[idx].strip()
        if not line or is_header_line(line):
            idx += 1
            continue

        sec_match = SECTION_RE.match(line)
        if sec_match:
            flush_current()
            current_section, current_section_title = sec_match.group(1), sec_match.group(2).strip()
            records.append(
                {
                    "section": current_section,
                    "level": "section",
                    "code": current_section,
                    "parent_code": None,
                    "title": current_section_title,
                    "description": "",
                }
            )
            idx += 1
            continue

        code_title_match = CODE_TITLE_RE.match(line)
        if code_title_match:
            flush_current()
            code = code_title_match.group(1)
            title = code_title_match.group(2).strip()
            current_record = {
                "section": current_section,
                "level": code_level(code),
                "code": code,
                "parent_code": None,
                "title": title,
                "_desc_lines": [],
            }
            idx += 1
            continue

        code_only_match = CODE_ONLY_RE.match(line)
        if code_only_match:
            code = code_only_match.group(1)
            title_parts: list[str] = []
            if current_record is not None:
                desc_lines = current_record.get("_desc_lines", [])
                if isinstance(desc_lines, list) and desc_lines:
                    title_parts.append(desc_lines.pop().strip())
            next_line = lines[idx + 1].strip() if idx + 1 < len(lines) else ""
            if (
                next_line
                and not is_header_line(next_line)
                and not SECTION_RE.match(next_line)
                and not CODE_TITLE_RE.match(next_line)
                and not CODE_ONLY_RE.match(next_line)
            ):
                title_parts.append(next_line)
                idx += 1

            flush_current()
            title = " ".join(part for part in title_parts if part).strip() or "[titulo_no_detectado]"
            current_record = {
                "section": current_section,
                "level": code_level(code),
                "code": code,
                "parent_code": None,
                "title": title,
                "_desc_lines": [],
            }
            idx += 1
            continue

        if current_record is not None:
            desc_lines = current_record.get("_desc_lines", [])
            if isinstance(desc_lines, list):
                desc_lines.append(line)
        idx += 1

    flush_current()
    return records


def assign_hierarchy(df: pd.DataFrame) -> pd.DataFrame:
    section_map = {
        row["code"]: row["title"]
        for _, row in df[df["level"] == "section"][["code", "title"]].iterrows()
    }
    code_map = {
        row["code"]: row["title"]
        for _, row in df[df["level"] != "section"][["code", "title"]].iterrows()
    }

    parent_codes: list[str | None] = []
    parent_titles: list[str | None] = []
    needs_review: list[bool] = []
    is_transport: list[bool] = []
    is_commute_work: list[bool] = []

    for _, row in df.iterrows():
        level = row["level"]
        code = str(row["code"])
        section = str(row["section"])
        title = str(row["title"])
        description = str(row["description"])

        if level == "section":
            parent_code = None
        elif level == "1digit":
            parent_code = section if section else None
        else:
            parent_code = code[:-1] if code[:-1] else None

        if parent_code is None:
            parent_title = None
        elif len(str(parent_code)) == 1 and str(parent_code).isalpha():
            parent_title = section_map.get(str(parent_code))
        else:
            parent_title = code_map.get(str(parent_code))

        commute = code == "14"

        # Decision rule:
        # We only mark transport=True when unambiguous for commuting-to-work code 14.
        # Other transport-looking titles are flagged as needs_review for manual validation.
        candidate_transport = is_transport_candidate(f"{title} {description}")
        if commute:
            transport = True
            review = False
        elif candidate_transport:
            transport = False
            review = True
        else:
            transport = False
            review = False

        if level != "section" and parent_code is not None and parent_title is None:
            review = True

        parent_codes.append(parent_code)
        parent_titles.append(parent_title)
        is_commute_work.append(commute)
        is_transport.append(transport)
        needs_review.append(review)

    df["parent_code"] = parent_codes
    df["parent_title"] = parent_titles
    df["is_commute_work"] = is_commute_work
    df["is_transport"] = is_transport
    df["needs_review"] = needs_review
    return df


def build_notes_sheet() -> pd.DataFrame:
    notes = [
        (
            "join_key_2024",
            "Para el diario ENUT 2024 (V_ENUT2024_600), usar P600_DSEM_ACT1 (codigo CAUTAL) para mapear con 'code'.",
        ),
        (
            "time_block",
            "Cada registro del diario representa bloques de 10 minutos; sumar bloques por persona-hogar para obtener duraciones.",
        ),
        (
            "commute_work",
            "El codigo 14 identifica traslados de ida y vuelta al trabajo y alimenta el indicador de tiempo de traslado al trabajo.",
        ),
        (
            "review_transport",
            "Revisar filas con needs_review=True antes de usar is_transport como clasificacion final.",
        ),
    ]
    return pd.DataFrame(notes, columns=["note_key", "note_text"])


def run(pdf_path: Path) -> Path:
    if not pdf_path.exists():
        raise FileNotFoundError(
            f"No se encontro PDF en {pdf_path}. Usa --pdf_path para indicar otra ruta."
        )

    lines = extract_pdf_lines(pdf_path)
    records = parse_cautal_lines(lines)
    if not records:
        raise RuntimeError("No se extrajeron codigos del PDF.")

    df = pd.DataFrame(records)
    df = assign_hierarchy(df)
    ordered_cols = [
        "section",
        "level",
        "code",
        "parent_code",
        "title",
        "parent_title",
        "description",
        "is_commute_work",
        "is_transport",
        "needs_review",
    ]
    df = df[ordered_cols]

    key_codes = df[df["code"].astype(str).isin(["14", "922"])].copy()
    notes_df = build_notes_sheet()

    output_path = Path.cwd() / OUTPUT_XLSX
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="cautal_codes", index=False)
        key_codes.to_excel(writer, sheet_name="key_codes", index=False)
        notes_df.to_excel(writer, sheet_name="notes", index=False)

    n_codes = int((df["level"] != "section").sum())
    print(f"Numero de codigos extraidos: {n_codes}")
    print(f"Excel generado: {output_path.exists()} -> {output_path}")
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Construye maestro relacional CAUTAL ENUT 2024 desde PDF.")
    parser.add_argument(
        "--pdf_path",
        type=Path,
        default=DEFAULT_PDF_PATH,
        help="Ruta del PDF CAUTAL ENUT 2024.",
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args()
    run(args.pdf_path)


if __name__ == "__main__":
    main()
