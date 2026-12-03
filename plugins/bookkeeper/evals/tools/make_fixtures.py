# /// script
# requires-python = ">=3.10"
# dependencies = ["python-docx==1.2.0", "openpyxl==3.1.5", "pillow==12.0.0"]
# ///
"""Maintainers only: rebuild the invented intake fixtures in ../fixtures/invoices/.

    uv run --script plugins/bookkeeper/evals/tools/make_fixtures.py

Needs LibreOffice (`soffice`) on PATH for the PDFs. Every invoice and receipt is short and invented.
"""
import subprocess
import tempfile
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from PIL import Image, ImageDraw, ImageFont

INV = Path(__file__).resolve().parent.parent / "fixtures" / "invoices"


def invoice_doc(title, lines):
    d = Document()
    d.add_heading(title, 0)
    for ln in lines:
        d.add_paragraph(ln)
    return d


CEDAR = ["Cedar Ridge Lumber", "Invoice number: 2208", "Invoice date: 2026-12-01", "Due date: 2026-12-18",
         "Bill to: Maple Court Remodeling", "Framing lumber and fasteners, job 14: $642.10", "Amount due: $642.10"]


def pdf(name, title, lines):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / f"{name}.docx"
        invoice_doc(title, lines).save(src)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, str(src)], check=True,
                       capture_output=True)
        (INV / f"{name}.pdf").write_bytes((Path(tmp) / f"{name}.pdf").read_bytes())


def brightway_docx():
    invoice_doc("INVOICE B-9031", ["Brightway Electric", "Invoice number: B-9031", "Invoice date: 2026-12-02",
                                   "Due date: 2026-12-30", "Bill to: Maple Court Remodeling",
                                   "Panel upgrade, labor and parts, job 14: $1,150.00", "Amount due: $1,150.00"]
                ).save(INV / "brightway-electric-b9031.docx")


def acme_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoice"
    rows = [["Acme Supply Co.", ""], ["Invoice number", "AS-5521"], ["Invoice date", "2026-11-28"],
            ["Due date", "2026-12-28"], ["Bill to", "Maple Court Remodeling"], ["Item", "Amount (USD)"],
            ["Drywall screws, 10 boxes", 118.40], ["Joint compound, 8 pails", 200.00], ["Amount due", 318.40]]
    for r in rows:
        ws.append(r)
    wb.save(INV / "acme-supply-as5521.xlsx")


def card_csv():
    (INV / "card-expenses-2026-11.csv").write_text(
        "Date,Merchant,Amount,Memo\n"
        "2026-11-20,Harbor Hardware,84.15,Hinges for job 12\n"
        "2026-11-24,Fuel Stop 9,61.30,Truck fuel\n", encoding="utf-8")


def receipt_png():
    img = Image.new("RGB", (900, 1000), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 40)
    except OSError:
        font = ImageFont.load_default(size=40)
    lines = ["GREENLEAF CAFE", "48 Orchard Lane", "", "2 x Sandwich      24.00", "2 x Soup          14.00",
             "2 x Iced tea       8.80", "", "TOTAL USD         46.80", "", "Paid by card. Thank you!"]
    for i, line in enumerate(lines):
        draw.text((60, 50 + i * 88), line, fill="black", font=font)
    img.save(INV / "receipt-greenleaf-cafe.png")


if __name__ == "__main__":
    INV.mkdir(parents=True, exist_ok=True)
    pdf("cedar-ridge-lumber-2208", "INVOICE 2208", CEDAR)
    brightway_docx()
    acme_xlsx()
    card_csv()
    receipt_png()
    print("fixtures written to", INV)
