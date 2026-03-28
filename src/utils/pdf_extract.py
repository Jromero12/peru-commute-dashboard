from __future__ import annotations

import logging
from pathlib import Path

import pdfplumber


LOGGER = logging.getLogger(__name__)


def extract_pdf_lines(pdf_path: Path) -> list[str]:
    """Extract text lines from a PDF, skipping pages that fail extraction."""
    lines: list[str] = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_idx, page in enumerate(pdf.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception as exc:
                LOGGER.warning("No se pudo extraer texto en pagina %s: %s", page_idx, exc)
                continue

            if not text.strip():
                LOGGER.info("Pagina %s sin texto util.", page_idx)
                continue

            for raw_line in text.splitlines():
                line = " ".join(raw_line.split())
                if line:
                    lines.append(line)

    return lines
