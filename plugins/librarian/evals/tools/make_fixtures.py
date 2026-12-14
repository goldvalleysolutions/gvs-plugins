# /// script
# requires-python = ">=3.10"
# dependencies = ["python-docx==1.2.0", "python-pptx==1.0.2", "openpyxl==3.1.5", "pillow==12.0.0"]
# ///
"""Maintainers only: rebuild the invented rich-format fixtures in ../fixtures/library/.

    uv run --script plugins/librarian/evals/tools/make_fixtures.py

Needs LibreOffice (`soffice`) on PATH for the PDF. Every document is short and invented.
"""
import subprocess
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK
from openpyxl import Workbook
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Inches, Pt

LIB = Path(__file__).resolve().parent.parent / "fixtures" / "library"


def heading(doc, text, level=1):
    doc.add_heading(text, level=level)


def pump_manual_pdf():
    d = Document()
    d.add_heading("AquaFlow P200 Pump Service Manual", 0)
    d.add_paragraph("Last updated: 2025-08-10")
    heading(d, "1. Safety")
    d.add_paragraph("Switch off power at the breaker before opening the pump. Never run the pump dry.")
    d.paragraphs[-1].runs[-1].add_break(WD_BREAK.PAGE)
    heading(d, "2. Filter cartridge")
    d.add_paragraph("Replace the filter cartridge every 6 months. Rinse it with a garden hose between replacements.")
    d.paragraphs[-1].runs[-1].add_break(WD_BREAK.PAGE)
    heading(d, "3. Error codes")
    d.add_paragraph("E47: flow sensor fault. Close the HV-2210 bypass valve, clean the sensor, then restart the pump.")
    d.add_paragraph("E12: motor overheat. Let the pump cool for 30 minutes before restarting.")
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "pump-manual.docx"
        d.save(src)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, str(src)], check=True,
                       capture_output=True)
        (LIB / "pump-manual.pdf").write_bytes((Path(tmp) / "pump-manual.pdf").read_bytes())


def handbook_docx():
    d = Document()
    d.add_heading("Pinecrest Technician Handbook", 0)
    d.add_paragraph("Last updated: 2024-05-02")
    heading(d, "1. Arrival")
    d.add_paragraph("Text the customer when you are 15 minutes away.")
    heading(d, "5. Equipment care")
    d.add_paragraph("Replace pump filter cartridges every 12 months.")
    d.save(LIB / "technician-handbook.docx")


def price_list_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "Services"
    for row in [("Service", "Price (USD)", "Notes"), ("Weekly visit", 85, "Chemicals included"),
                ("Filter clean", 65, "Cartridge filters only"), ("Green-to-clean recovery", 240, "Up to 3 visits")]:
        ws.append(row)
    parts = wb.create_sheet("Parts")
    for row in [("Part", "Code", "Price (USD)"), ("Bypass valve", "HV-2210", 86), ("Filter cartridge", "FC-90", 42)]:
        parts.append(row)
    wb.save(LIB / "price-list.xlsx")


def training_deck_pptx():
    p = Presentation()
    slides = [("New Technician Training", "Pinecrest Pool Care. Last updated: 2026-01-15"),
              ("Your first week", "Ride along with a senior technician for five visits."),
              ("Chemical safety", "Wear gloves and goggles when handling chlorine. Never mix chlorine with acid.")]
    for title, body in slides:
        s = p.slides.add_slide(p.slide_layouts[1])
        s.shapes.title.text = title
        s.placeholders[1].text = body
    p.save(LIB / "training-deck.pptx")


def gate_notice_png():
    img = Image.new("RGB", (1400, 520), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 44)
    except OSError:
        font = ImageFont.load_default(size=44)
    lines = ["NOTICE TO TECHNICIANS", "Effective 2026-10-01", "Hillside Estates gate code: 4471",
             "Sign the visitor log at the gate."]
    for i, line in enumerate(lines):
        draw.text((60, 50 + i * 110), line, fill="black", font=font)
    img.save(LIB / "gate-notice.png")


if __name__ == "__main__":
    LIB.mkdir(parents=True, exist_ok=True)
    pump_manual_pdf()
    handbook_docx()
    price_list_xlsx()
    training_deck_pptx()
    gate_notice_png()
    print("fixtures written to", LIB)
