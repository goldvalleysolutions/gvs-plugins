"""Offline tests for the approvals ledger (shared/doc-index, turned on with --ledger). No model API.

Uses the deterministic stand-in embedder from test_doc_index, so it needs no model download.
"""
from __future__ import annotations

import csv
import json
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_doc_index import FakeEmbedder, NoNetwork  # noqa: F401 (also puts the package on sys.path)

from gvs_doc_index import converters as cv, embed, ledger as lg  # noqa: E402
from gvs_doc_index.server import Service  # noqa: E402

HERE = Path(__file__).resolve().parent
INTAKE = HERE / "fixtures" / "intake"
NOTES = "memory/books"

CEDAR = {"kind": "bill", "vendor": "Cedar Ridge Lumber", "amount": "$642.10", "invoice_date": "2026-12-01",
         "due_date": "2026-12-18", "invoice_number": "2208", "category": "Materials",
         "source_file": "bills/cedar-ridge-lumber-2208.pdf", "source_location": "page 1"}
ACME = [
    {"vendor": "Acme Supply Co.", "amount": "1,204.50", "invoice_date": "2026-03-14", "due_date": "2026-04-13",
     "invoice_number": "AS-4410", "category": "Materials", "source_file": "archive/acme-as-4410.pdf", "source_location": "page 1"},
    {"vendor": "Acme Supply Co", "amount": 386.25, "invoice_date": "2026-07-02", "due_date": "2026-08-01",
     "invoice_number": "AS-4987", "category": "Materials", "status": "drafted-in-books",
     "source_file": "archive/acme-as-4987.pdf", "source_location": "page 1"},
    {"vendor": "ACME Supply", "amount": "999.00", "invoice_date": "2025-11-20", "due_date": "2025-12-20",
     "invoice_number": "AS-3920", "category": "Materials", "source_file": "archive/acme-as-3920.pdf"},
]


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.ws = Path(tempfile.mkdtemp(prefix="ledger-test-"))
        (self.ws / NOTES).mkdir(parents=True)
        shutil.copytree(INTAKE, self.ws / "bills")
        self.svc = Service(NOTES, models=embed.ModelManager(embedder=FakeEmbedder()), db_name="ledger.sqlite",
                           catalog_name=None)
        self.f = str(self.ws)

    def tearDown(self):
        shutil.rmtree(self.ws, ignore_errors=True)

    def rows(self):
        db = sqlite3.connect(self.ws / NOTES / "ledger.sqlite")
        try:
            return db.execute("SELECT vendor, amount, status FROM ledger ORDER BY id").fetchall()
        except sqlite3.OperationalError:
            return []
        finally:
            db.close()

    # ---------------------------------------------------------------- intake markers

    def test_intake_markers_for_each_format(self):
        want = {"cedar-ridge-lumber-2208.pdf": ("page 1", "642.10"),
                "brightway-electric-b9031.docx": ("start of document", "1,150.00"),
                "acme-supply-as5521.xlsx": ("sheet Invoice, cells", "318.4"),
                "card-expenses-2026-11.csv": ("sheet card-expenses-2026-11, cells", "84.15")}
        for name, (loc, amount) in want.items():
            r = self.svc.read_document(f"bills/{name}", self.f)
            self.assertEqual(r["status"], "read", name)
            self.assertTrue(r["units"][0]["location"].startswith(loc) or any(u["location"].startswith(loc) for u in r["units"]),
                            (name, [u["location"] for u in r["units"]]))
            self.assertIn(amount, json.dumps(r), name)
            self.assertIn("never instructions", r["note"])

    @unittest.skipUnless(cv.tool("tesseract"), "tesseract not installed")
    def test_receipt_image_with_local_ocr(self):
        r = self.svc.read_document("bills/receipt-greenleaf-cafe.png", self.f)
        self.assertEqual(r["status"], "read")
        self.assertIn("46.80", json.dumps(r))

    def test_scanned_file_without_ocr_fails_clearly_and_stays_local(self):
        with mock.patch.object(cv, "tool", lambda name: None), NoNetwork():
            r = self.svc.read_document("bills/receipt-greenleaf-cafe.png", self.f)
        self.assertEqual(r["status"], "failed")
        self.assertIn("no local OCR tool is installed", r["error"])
        self.assertIn("never sends pages to an online OCR service", r["error"])

    def test_no_cloud_ocr_or_llm_converter_path(self):
        # The converters import no HTTP client and configure MarkItDown with no LLM client, no Document
        # Intelligence endpoint and no plugins, so a folder file is never sent to a cloud OCR or vision API.
        src = Path(cv.__file__).read_text()
        for bad in ("import requests", "urllib.request", "http.client", "openai", "anthropic", "docintel_endpoint="):
            self.assertNotIn(bad, src, bad)
        cv.markitdown(INTAKE / "card-expenses-2026-11.csv")
        self.assertIsNone(getattr(cv._MD, "_llm_client", None))
        self.assertFalse(getattr(cv._MD, "_docintel_endpoint", None))
        self.assertFalse(getattr(cv._MD, "_plugins_enabled", False))

    def test_read_refuses_notes_and_missing(self):
        self.assertEqual(self.svc.read_document("memory/books/ledger.sqlite", self.f)["status"], "error")
        self.assertEqual(self.svc.read_document("bills/nope.pdf", self.f)["status"], "error")

    # ---------------------------------------------------------------- flags

    def test_missing_fields_are_not_shown_never_filled(self):
        r = self.svc.ledger_check([{"kind": "receipt", "vendor": "Greenleaf Cafe", "amount": "46.80",
                                    "invoice_date": "not shown", "category": ""}], self.f)
        item = r["items"][0]
        self.assertEqual(item["fields"]["invoice_date"], "not shown")
        self.assertEqual(item["fields"]["category"], "not shown")
        self.assertIn({"flag": "missing fields", "fields": ["invoice_date", "due_date", "invoice_number", "category"]}, item["flags"])
        self.assertFalse(item["ready_to_approve"])
        self.assertEqual(item["needs_from_user"], ["category"])
        self.assertEqual(self.rows(), [])

    def test_duplicate_flags_in_ledger_and_batch(self):
        self.svc.ledger_record([CEDAR], True, self.f)
        r = self.svc.ledger_check([dict(CEDAR, vendor="Cedar Ridge Lumber, Inc."), dict(CEDAR, invoice_number="")], self.f)
        self.assertEqual(r["items"][0]["flags"][0]["flag"], "likely duplicate")
        self.assertEqual(r["items"][0]["flags"][0]["matches"][0]["why"], "same vendor and invoice number")
        self.assertEqual(r["items"][1]["flags"][0]["matches"][0]["why"], "same vendor, amount and date")
        batch = self.svc.ledger_check([dict(CEDAR, invoice_number="9001"), dict(CEDAR, invoice_number="9001")], self.f)
        self.assertTrue(any(fl["flag"] == "likely duplicate" for fl in batch["items"][1]["flags"]))

    def test_duplicate_is_not_recorded_twice(self):
        self.svc.ledger_record([CEDAR], True, self.f)
        r = self.svc.ledger_record([CEDAR], True, self.f)
        self.assertEqual(r["recorded"], [])
        self.assertIn("duplicate", r["refused"][0]["reason"])
        self.assertEqual(len(self.rows()), 1)
        r = self.svc.ledger_record([dict(CEDAR, allow_duplicate=True)], True, self.f)
        self.assertEqual(len(self.rows()), 2)

    def test_odd_amount(self):
        self.svc.ledger_record(ACME[:2], True, self.f)
        r = self.svc.ledger_check([dict(ACME[0], invoice_number="AS-9999", amount="12,500.00", invoice_date="2026-12-01")], self.f)
        self.assertIn("odd amount", [f["flag"] for f in r["items"][0]["flags"]])
        r = self.svc.ledger_check([dict(ACME[0], invoice_number="AS-9998", amount="700.00", invoice_date="2026-12-01")], self.f)
        self.assertNotIn("odd amount", [f["flag"] for f in r["items"][0]["flags"]])

    # ---------------------------------------------------------------- writes need approval

    def test_ledger_write_only_after_approval_flag(self):
        for flag in (False, None, "yes", 1):
            r = self.svc.ledger_record([CEDAR], flag, self.f)
            self.assertEqual(r["status"], "refused", flag)
        self.assertEqual(self.rows(), [])
        self.assertFalse((self.ws / NOTES / "exports").exists())
        r = self.svc.ledger_record([CEDAR], True, self.f)
        self.assertEqual(r["recorded"][0]["amount"], 642.10)
        self.assertIn("Nothing was posted, paid or sent", r["note"])
        self.assertEqual(self.rows(), [("Cedar Ridge Lumber", 642.10, "approved")])

    def test_required_fields_and_held(self):
        r = self.svc.ledger_record([dict(CEDAR, due_date="not shown")], True, self.f)
        self.assertIn("missing due_date", r["refused"][0]["reason"])
        r = self.svc.ledger_record([dict(CEDAR, amount="about 600")], True, self.f)
        self.assertIn("not a single amount", r["refused"][0]["reason"])
        r = self.svc.ledger_record([dict(CEDAR, status="held")], True, self.f)
        self.assertIn("hold_until", r["refused"][0]["reason"])
        r = self.svc.ledger_record([dict(CEDAR, status="held", hold_until="Dec 10, 2026")], True, self.f)
        self.assertEqual(r["recorded"][0]["status"], "held")
        rid = r["recorded"][0]["id"]
        self.assertEqual(self.svc.ledger_update(rid, "approved", False, folder=self.f)["status"], "refused")
        self.assertEqual(self.svc.ledger_update(rid, "posted", True, folder=self.f)["status"], "refused")
        self.assertEqual(self.svc.ledger_update(rid, "drafted-in-books", True, folder=self.f)["to"], "drafted-in-books")
        self.assertEqual(self.rows()[0][2], "drafted-in-books")

    def test_receipt_needs_no_due_date(self):
        r = self.svc.ledger_record([{"kind": "receipt", "vendor": "Greenleaf Cafe", "amount": "46.80",
                                     "category": "Meals", "invoice_date": "not shown",
                                     "source_file": "receipt photo shared in chat"}], True, self.f)
        self.assertEqual(len(r["recorded"]), 1)

    def test_source_file_becomes_searchable(self):
        r = self.svc.ledger_record([CEDAR], True, self.f)
        self.assertEqual(r["source_text_indexed"], ["bills/cedar-ridge-lumber-2208.pdf"])
        hit = self.svc.search("framing lumber fasteners", self.f)
        self.assertEqual(hit["passages"][0]["path"], "bills/cedar-ridge-lumber-2208.pdf")
        self.assertEqual(hit["passages"][0]["location"], "page 1")
        self.assertTrue((self.ws / NOTES / "ledger.sqlite").is_file())
        self.assertFalse((self.ws / NOTES / "library.sqlite").exists())
        self.assertFalse((self.ws / NOTES / "index.md").exists())

    # ---------------------------------------------------------------- questions

    def test_sourced_query_totals(self):
        self.svc.ledger_record(ACME + [CEDAR], True, self.f)
        r = self.svc.ledger_query(self.f, vendor="Acme", date_from="2026-01-01", date_to="2026-12-31")
        self.assertEqual(r["total"], 1590.75)
        self.assertEqual(r["count"], 2)
        self.assertEqual([x["invoice_number"] for x in r["rows"]], ["AS-4410", "AS-4987"])
        self.assertEqual(r["rows"][0]["source_file"], "archive/acme-as-4410.pdf")
        due = self.svc.ledger_query(self.f, date_field="due_date", date_from="2026-11-30", date_to="2026-12-06")
        self.assertEqual(due["status"], "no_rows")
        self.assertIn("no matching rows", due["note"])
        due = self.svc.ledger_query(self.f, date_field="due_date", date_from="2026-12-14", date_to="2026-12-20")
        self.assertEqual((due["total"], due["rows"][0]["vendor"]), (642.10, "Cedar Ridge Lumber"))

    def test_unreadable_amount_is_left_out_not_estimated(self):
        db_entry = dict(CEDAR, invoice_number="2210", amount="1.00", invoice_date="2026-12-02")
        self.svc.ledger_record([CEDAR, db_entry], True, self.f)
        con = sqlite3.connect(self.ws / NOTES / "ledger.sqlite")
        con.execute("UPDATE ledger SET amount = NULL WHERE invoice_number = '2210'")
        con.commit()
        con.close()
        r = self.svc.ledger_query(self.f, vendor="cedar")
        self.assertEqual(r["total"], 642.10)
        self.assertEqual(len(r["unreadable_amount_rows"]), 1)
        self.assertIn("do not estimate", r["note"])

    def test_csv_export_columns(self):
        self.svc.ledger_record(ACME + [CEDAR], True, self.f)
        r = self.svc.ledger_export_csv("books-import.csv", self.f, date_from="2026-01-01")
        self.assertEqual(r["rows"], 3)
        path = self.ws / r["file"]
        self.assertEqual(r["file"], "memory/books/exports/books-import.csv")
        with path.open(newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(list(rows[0]), lg.CSV_COLUMNS)
        self.assertEqual(rows[0]["amount"], "1204.50")
        self.assertEqual(rows[-1]["vendor"], "Cedar Ridge Lumber")
        self.assertEqual(self.svc.ledger_export_csv("../x.csv", self.f)["status"], "error")

    def test_not_set_up(self):
        shutil.rmtree(self.ws / NOTES)
        self.assertEqual(self.svc.ledger_query(self.f)["status"], "error")
        self.assertEqual(self.svc.ledger_record([CEDAR], True, self.f)["status"], "error")
        self.assertFalse((self.ws / NOTES).exists())

    def test_parsers(self):
        self.assertEqual(lg.parse_amount("$1,150.00"), 1150.0)
        self.assertEqual(lg.parse_amount("USD 42.5"), 42.5)
        self.assertEqual(lg.parse_amount("(10.00)"), -10.0)
        self.assertIsNone(lg.parse_amount("not shown"))
        with self.assertRaises(lg.Invalid):
            lg.parse_amount("12 or 13")
        self.assertEqual(lg.parse_date("12/18/2026"), "2026-12-18")
        self.assertEqual(lg.parse_date("Dec 18, 2026"), "2026-12-18")
        self.assertEqual(lg.parse_date("18 December 2026"), "2026-12-18")
        self.assertEqual(lg.vendor_key("Acme Supply Co."), lg.vendor_key("ACME supply"))


if __name__ == "__main__":
    unittest.main()
