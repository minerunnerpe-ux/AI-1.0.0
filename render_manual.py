"""Render MANUAL.md to MANUAL.pdf using only the standard library."""

from __future__ import annotations

import sys
from pathlib import Path

PAGE_WIDTH, PAGE_HEIGHT = 595, 842
MARGIN = 56
FONT_FILES = {"F1": "Helvetica", "F2": "Helvetica-Bold", "F3": "Courier"}
TRANSLATIONS = str.maketrans(
    {
        "—": "-",
        "–": "-",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "…": "...",
        "•": "-",
        "\t": "    ",
    }
)
LINE = tuple[str, int, str]


def wrap(text: str, size: int) -> list[str]:
    limit = max(20, int((PAGE_WIDTH - 2 * MARGIN) / (size * 0.5)))
    lines: list[str] = []
    for word in text.split():
        while len(word) > limit:
            lines.append(word[:limit])
            word = word[limit:]
        if word:
            lines.append(word)
    merged: list[str] = []
    for word in lines:
        if merged and len(merged[-1]) + 1 + len(word) <= limit:
            merged[-1] = f"{merged[-1]} {word}"
        else:
            merged.append(word)
    return merged or [""]


def markdown_lines(markdown: str) -> list[LINE]:
    rendered: list[LINE] = []
    in_code = False
    for raw in markdown.splitlines():
        stripped = raw.rstrip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            for part in wrap(stripped.replace("\t", "    ") or " ", 8):
                rendered.append((part, 8, "F3"))
            continue
        if not stripped:
            rendered.append(("", 6, "F1"))
            continue
        if stripped.startswith("### "):
            rendered.append((stripped[4:], 11, "F2"))
        elif stripped.startswith("## "):
            rendered.append((stripped[3:], 13, "F2"))
        elif stripped.startswith("# "):
            rendered.append((stripped[2:], 17, "F2"))
        elif stripped.lstrip().startswith(("- ", "* ")):
            body = stripped.lstrip()[2:]
            for index, part in enumerate(wrap(body, 10)):
                rendered.append((("- " if index == 0 else "  ") + part, 10, "F1"))
        elif stripped.startswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if not all(set(cell) <= set("-: ") for cell in cells):
                rendered.append(("    " + "  |  ".join(cells), 9, "F1"))
        else:
            for part in wrap(stripped.replace("**", "").replace("`", ""), 10):
                rendered.append((part, 10, "F1"))
    return rendered


def pdf_escape(text: str) -> str:
    cleaned = text.translate(TRANSLATIONS)
    cleaned = cleaned.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return cleaned.encode("latin-1", "replace").decode("latin-1")


def build_pdf(lines: list[LINE]) -> bytes:
    pages: list[list[str]] = [[]]
    y = PAGE_HEIGHT - MARGIN
    for text, size, font in lines:
        leading = size * 1.45
        if y - leading < MARGIN:
            pages.append([])
            y = PAGE_HEIGHT - MARGIN
        pages[-1].append(f"/{font} {size} Tf {leading:.1f} TL ({pdf_escape(text)}) Tj T*")
        y -= leading
    page_objects: list[str] = []
    stream_objects: list[str] = []
    for page in pages:
        body = f"BT 1 0 0 1 {MARGIN} {PAGE_HEIGHT - MARGIN:.1f} Tm " + " ".join(page) + " ET"
        page_objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
            "/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> "
            "/Contents {stream_ref} 0 R >>"
        )
        stream_objects.append(body)
    objects: list[str] = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{' '.join(f'{6 + 2 * i} 0 R' for i in range(len(pages)))}] "
        f"/Count {len(pages)} >>",
    ] + [f"<< /Type /Font /Subtype /Type1 /BaseFont /{name} >>" for name in FONT_FILES.values()]
    for page_number, page in enumerate(page_objects):
        objects.append(page.replace("{stream_ref}", str(7 + 2 * page_number)))
        stream = stream_objects[page_number]
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{number} 0 obj\n{body}\nendobj\n".encode("latin-1"))
    xref_at = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    out.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        out.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))
    trailer = f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_at}\n%%EOF\n"
    out.extend(trailer.encode("latin-1"))
    return bytes(out)


def render(source: Path, target: Path) -> str:
    document = build_pdf(markdown_lines(source.read_text(encoding="utf-8")))
    target.write_bytes(document)
    valid = document.startswith(b"%PDF-") and document.rstrip().endswith(b"%%EOF")
    return f"{len(document)} bytes, structural check: {valid}"


if __name__ == "__main__":
    manual = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("MANUAL.md")
    output = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("MANUAL.pdf")
    print(f"rendered {manual} -> {output}: {render(manual, output)}")
