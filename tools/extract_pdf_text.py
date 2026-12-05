"""Dump a PDF's text, page by page, for rewriting into Fraiserizer entries.

Writes <out>/pages.txt with a "=== page N ===" marker before every page.
Use --layout for PDFs whose plain extraction loses the spaces between words
(e.g. the Latin phrase dictionary).

Usage:
    python tools/extract_pdf_text.py <pdf> <out_dir> [--layout]
"""
import re
import sys
import warnings
from pathlib import Path

import pypdf

warnings.filterwarnings("ignore")


def page_text(page, layout: bool) -> str:
    if layout:
        text = page.extract_text(extraction_mode="layout") or ""
        lines = [re.sub(r" {2,}", " ", line).rstrip() for line in text.splitlines()]
        text = "\n".join(line for line in lines if line.strip())
    else:
        text = page.extract_text() or ""
    # Bullet glyph used by some dictionaries before example sentences.
    return text.replace("/H17040", "• ")


def main() -> None:
    pdf, out = Path(sys.argv[1]), Path(sys.argv[2])
    layout = "--layout" in sys.argv
    out.mkdir(parents=True, exist_ok=True)
    reader = pypdf.PdfReader(str(pdf))
    with open(out / "pages.txt", "w", encoding="utf-8") as f:
        for i, page in enumerate(reader.pages, 1):
            f.write(f"=== page {i} ===\n{page_text(page, layout)}\n")
    print(f"{pdf.name}: {len(reader.pages)} pages -> {out / 'pages.txt'}")


if __name__ == "__main__":
    main()
