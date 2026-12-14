"""Turn a document into located text units, then into passages with citation metadata.

A format is one registry add-on: write a function that takes a path and returns `Converted`, and
decorate it with `@register(".ext", kind="...")`. Location markers are part of the contract:
PDFs give pages, decks give slides, spreadsheets give a sheet and cell range, and text, HTML and
Word give sections.

Local only. MarkItDown runs with plugins off, no LLM client and no Azure Document Intelligence, so it
never sends a page off the machine. Scanned pages and images are read with a local OCR tool
(OCRmyPDF or Tesseract) when one is installed; otherwise the file fails with a clear message.
"""
from __future__ import annotations

import csv
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .textproc import heading_of, written_date

TARGET_CHARS = 900     # a passage is "a few paragraphs"
MAX_CHARS = 1600
SHEET_ROWS = 15        # spreadsheet rows per passage
MIN_PAGE_TEXT = 20     # a PDF page with less text than this is treated as scanned


class ConversionError(Exception):
    """The file could not be read. The message is shown to the user as is."""


@dataclass
class Unit:
    text: str
    page: int | None = None
    slide: int | None = None
    sheet: str | None = None
    cell_range: str | None = None
    section: str | None = None


@dataclass
class Converted:
    title: str
    kind: str
    units: list[Unit]
    notes: list[str] = field(default_factory=list)
    full_text: str = ""


@dataclass
class Passage:
    text: str
    location: str
    page: int | None = None
    slide: int | None = None
    sheet: str | None = None
    cell_range: str | None = None
    section: str | None = None


Converter = Callable[[Path], Converted]
REGISTRY: dict[str, tuple[str, Converter]] = {}


def register(*exts: str, kind: str):
    def deco(fn: Converter) -> Converter:
        for e in exts:
            REGISTRY[e.lower()] = (kind, fn)
        return fn
    return deco


def supported(path: Path) -> bool:
    return path.suffix.lower() in REGISTRY


def convert(path: Path) -> Converted:
    entry = REGISTRY.get(path.suffix.lower())
    if not entry:
        raise ConversionError(f"{path.suffix or 'files without an extension'} is not a supported format.")
    try:
        out = entry[1](path)
    except ConversionError:
        raise
    except Exception as exc:  # a damaged or password-protected file
        raise ConversionError(f"could not be read ({type(exc).__name__}). It may be damaged or password protected.")
    out.units = [u for u in out.units if u.text.strip()]
    if not out.units:
        raise ConversionError("has no readable text.")
    if not out.full_text:
        out.full_text = "\n\n".join(u.text for u in out.units)
    return out


# ------------------------------------------------------------------ shared helpers

_MD = None


def markitdown(path: Path) -> str:
    global _MD
    if _MD is None:
        from markitdown import MarkItDown
        # Plugins off; no llm_client, no docintel_endpoint: nothing leaves the machine.
        _MD = MarkItDown(enable_plugins=False)
    return _MD.convert(str(path)).text_content or ""


def first_line_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        s = line.strip().lstrip("#").strip().strip("*").strip()
        if s and not s.startswith("<!--") and not s.startswith("|"):
            return s[:120] if len(s) <= 120 else fallback
    return fallback


def sectioned(text: str, **loc) -> list[Unit]:
    """Split Markdown-like text into units at headings; each unit keeps its heading as `section`."""
    units, cur, buf = [], loc.pop("section", None), []
    for line in text.splitlines():
        h = heading_of(line)
        if h:
            if "".join(buf).strip():
                units.append(Unit("\n".join(buf).strip(), section=cur, **loc))
            cur, buf = h, [line.strip().lstrip("#").strip()]
        else:
            buf.append(line)
    if "".join(buf).strip():
        units.append(Unit("\n".join(buf).strip(), section=cur, **loc))
    return units


def tool(name: str) -> str | None:
    return shutil.which(name)


def ocr_status() -> dict:
    return {"ocrmypdf": bool(tool("ocrmypdf")), "tesseract": bool(tool("tesseract")),
            "pdftoppm": bool(tool("pdftoppm"))}


OCR_HELP = ("Install a local OCR tool (Tesseract, or OCRmyPDF), then run reindex. "
            "This connector never sends pages to an online OCR service.")


def tesseract_image(path: Path) -> str:
    exe = tool("tesseract")
    if not exe:
        raise ConversionError("is an image or scanned page, and no local OCR tool is installed. " + OCR_HELP)
    r = subprocess.run([exe, str(path), "stdout"], capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise ConversionError("could not be read by the local OCR tool.")
    return r.stdout


# ------------------------------------------------------------------ formats

@register(".md", ".markdown", ".txt", kind="text")
def text_file(path: Path) -> Converted:
    text = path.read_text(encoding="utf-8", errors="replace")
    return Converted(first_line_title(text, path.stem), "text", sectioned(text), full_text=text)


@register(".docx", kind="word")
def word(path: Path) -> Converted:
    text = markitdown(path)
    return Converted(first_line_title(text, path.stem), "word", sectioned(text), full_text=text)


@register(".html", ".htm", kind="html")
def html(path: Path) -> Converted:
    text = markitdown(path)
    return Converted(first_line_title(text, path.stem), "html", sectioned(text), full_text=text)


SLIDE_RE = re.compile(r"<!--\s*Slide number:\s*(\d+)\s*-->")


@register(".pptx", kind="deck")
def deck(path: Path) -> Converted:
    text = markitdown(path)
    parts = SLIDE_RE.split(text)
    units = []
    for i in range(1, len(parts) - 1, 2):
        n, body = int(parts[i]), parts[i + 1].strip()
        title = next((ln.lstrip("#").strip() for ln in body.splitlines() if ln.startswith("#")), None)
        units.append(Unit(body.replace("# ", "", 1) if title else body, slide=n, section=title))
    title = units[0].section if units and units[0].section else path.stem
    return Converted(title, "deck", units, full_text=text)


def _col(n: int) -> str:
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _rows_to_units(sheet: str, rows: list[tuple[int, list[str]]], first_col: int) -> list[Unit]:
    """rows: (sheet row number, cell texts). The first row is treated as the header and repeated."""
    if not rows:
        return []
    width = max(len(r) for _, r in rows)
    last_col = _col(first_col + width - 1)
    fmt = lambda cells: "| " + " | ".join(cells + [""] * (width - len(cells))) + " |"
    header_no, header = rows[0]
    body = rows[1:] or rows
    units = []
    for i in range(0, len(body), SHEET_ROWS):
        chunk = body[i:i + SHEET_ROWS]
        lines = [f"Sheet: {sheet}", fmt(header)] + ([fmt(c) for _, c in chunk] if rows[1:] else [])
        rng = f"{_col(first_col)}{chunk[0][0]}:{last_col}{chunk[-1][0]}"
        units.append(Unit("\n".join(lines), sheet=sheet, cell_range=rng))
    return units


def _cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).replace("|", "/").replace("\n", " ").strip()


@register(".xlsx", ".xlsm", kind="spreadsheet")
def spreadsheet(path: Path) -> Converted:
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    units = []
    try:
        for ws in wb.worksheets:
            rows, first_col = [], None
            for row in ws.iter_rows():
                cells = [(c.column, _cell(c.value)) for c in row if getattr(c, "column", None) and _cell(c.value)]
                if not cells:
                    continue
                first_col = min(first_col or 10**6, cells[0][0])
                rows.append((row[0].row, cells))
            if not rows:
                continue
            width_from = first_col
            table = []
            for r, cells in rows:
                last = max(c for c, _ in cells)
                vals = {c: v for c, v in cells}
                table.append((r, [vals.get(c, "") for c in range(width_from, last + 1)]))
            units += _rows_to_units(ws.title, table, width_from)
    finally:
        wb.close()
    return Converted(path.stem, "spreadsheet", units)


@register(".xls", kind="spreadsheet")
def old_spreadsheet(path: Path) -> Converted:
    # MarkItDown reads legacy .xls by sheet; the cell range is not known reliably, so only the sheet is kept.
    text = markitdown(path)
    units = []
    for block in re.split(r"(?m)^## ", text):
        if not block.strip():
            continue
        name, _, body = block.partition("\n")
        units.append(Unit(f"Sheet: {name.strip()}\n{body.strip()}", sheet=name.strip()))
    return Converted(path.stem, "spreadsheet", units, full_text=text)


@register(".csv", kind="spreadsheet")
def csv_file(path: Path) -> Converted:
    with path.open(newline="", encoding="utf-8", errors="replace") as fh:
        rows = [(i, [_cell(c) for c in row]) for i, row in enumerate(csv.reader(fh), 1) if any(c.strip() for c in row)]
    return Converted(path.stem, "spreadsheet", _rows_to_units(path.stem, rows, 1))


def _pdf_pages_text(path: Path) -> list[str]:
    """Per-page text. MarkItDown's PDF output separates pages with form feeds; if the count does not
    match the real page count, read each page with pdfminer (MarkItDown's own PDF engine)."""
    from pdfminer.pdfpage import PDFPage
    with path.open("rb") as fh:
        count = sum(1 for _ in PDFPage.get_pages(fh))
    text = markitdown(path)
    pages = text.split("\f")
    if len(pages) > count and not "".join(pages[count:]).strip():
        pages = pages[:count]
    if len(pages) == count:
        return pages
    from pdfminer.high_level import extract_text
    return [extract_text(str(path), page_numbers=[i]) for i in range(count)]


def _ocr_pdf(path: Path, pages: list[str]) -> tuple[list[str], list[str]]:
    """OCR the pages that have no text layer, with local tools only. Returns (pages, notes)."""
    empty = [i for i, t in enumerate(pages) if len(t.strip()) < MIN_PAGE_TEXT]
    if not empty:
        return pages, []
    st = ocr_status()
    with tempfile.TemporaryDirectory() as tmp:
        if st["ocrmypdf"]:
            out = Path(tmp) / "ocr.pdf"
            r = subprocess.run([tool("ocrmypdf"), "--skip-text", "--quiet", str(path), str(out)],
                               capture_output=True, text=True, timeout=1800)
            if r.returncode == 0 and out.exists():
                from pdfminer.high_level import extract_text
                for i in empty:
                    pages[i] = extract_text(str(out), page_numbers=[i])
                return pages, [f"read {len(empty)} scanned page(s) with local OCR"]
        if st["tesseract"] and st["pdftoppm"]:
            for i in empty:
                prefix = Path(tmp) / f"p{i}"
                subprocess.run([tool("pdftoppm"), "-r", "300", "-png", "-f", str(i + 1), "-l", str(i + 1),
                                str(path), str(prefix)], check=True, capture_output=True, timeout=600)
                img = sorted(Path(tmp).glob(f"p{i}*.png"))
                pages[i] = tesseract_image(img[0]) if img else ""
            return pages, [f"read {len(empty)} scanned page(s) with local OCR"]
    if len(empty) == len(pages):
        raise ConversionError("is a scanned PDF with no text layer, and no local OCR tool is installed. " + OCR_HELP)
    return pages, [f"{len(empty)} scanned page(s) were skipped: no local OCR tool is installed. " + OCR_HELP]


@register(".pdf", kind="pdf")
def pdf(path: Path) -> Converted:
    pages, notes = _ocr_pdf(path, _pdf_pages_text(path))
    units, section = [], None
    for n, page in enumerate(pages, 1):
        for u in sectioned(page, page=n, section=section):
            units.append(u)
            section = u.section
    full = "\n\n".join(pages)
    return Converted(first_line_title(full, path.stem), "pdf", units, notes, full_text=full)


@register(".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp", kind="image")
def image(path: Path) -> Converted:
    from PIL import Image
    with Image.open(path) as im:
        w, h = im.size
    text = tesseract_image(path).strip()
    if len(text) < 3:
        raise ConversionError("is an image with no readable text.")
    desc = f"Image {path.name}, {w} x {h} pixels. Text read with local OCR:\n{text}"
    return Converted(first_line_title(text, path.stem), "image", [Unit(desc, section="image text")], full_text=text)


# ------------------------------------------------------------------ passages

def location_label(u: Unit | Passage) -> str:
    if u.page is not None:
        return f"page {u.page}"
    if u.slide is not None:
        return f"slide {u.slide}"
    if u.sheet is not None:
        return f"sheet {u.sheet}" + (f", cells {u.cell_range}" if u.cell_range else "")
    if u.section:
        return f"section {u.section}"
    return "start of document"


def _split(text: str) -> list[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    out, buf = [], ""
    for p in paras:
        while len(p) > MAX_CHARS:  # one very long paragraph: cut at a sentence end
            cut = p.rfind(". ", 0, MAX_CHARS)
            cut = cut + 1 if cut > TARGET_CHARS // 2 else MAX_CHARS
            if buf:
                out.append(buf)
                buf = ""
            out.append(p[:cut].strip())
            p = p[cut:].strip()
        if buf and len(buf) + len(p) > TARGET_CHARS:
            out.append(buf)
            buf = p
        else:
            buf = f"{buf}\n\n{p}" if buf else p
    if buf:
        out.append(buf)
    return out


def passages(conv: Converted) -> list[Passage]:
    out = []
    for u in conv.units:
        for chunk in (_split(u.text) if u.sheet is None else [u.text]):
            out.append(Passage(chunk, location_label(u), u.page, u.slide, u.sheet, u.cell_range, u.section))
    return out


def document_date(conv: Converted) -> str:
    return written_date(conv.full_text)


def sections_of(conv: Converted, limit: int = 8) -> list[str]:
    seen = []
    for u in conv.units:
        s = u.section or (f"sheet {u.sheet}" if u.sheet else None)
        if s and s not in seen:
            seen.append(s)
    return seen[:limit]
