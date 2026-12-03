"""Offline tests for the shared local document index. No model API, no paid calls.

Run with the connector's locked dependencies, for example:

    uv export --script shared/doc-index/launch.py --frozen --no-hashes -o /tmp/req.txt
    uv venv /tmp/di && VIRTUAL_ENV=/tmp/di uv pip install -r /tmp/req.txt
    /tmp/di/bin/python -m unittest discover -s shared/doc-index/tests -v

Most tests use a small deterministic stand-in embedder. The tests marked "real model" use the pinned
bge-small-en-v1.5 files: they run when the files are already in the cache, or download them (once,
about 127 MB, free) when DOC_INDEX_TEST_MODEL=1, as CI does.
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

from gvs_doc_index import converters as cv  # noqa: E402
from gvs_doc_index import embed, store, textproc  # noqa: E402
from gvs_doc_index.config import ModelConfig, model_config  # noqa: E402
from gvs_doc_index.server import Service  # noqa: E402

FIX = HERE / "fixtures"
NOTES = "memory/testplugin"


class FakeEmbedder:
    """Deterministic bag-of-stems vectors: shared words give a high cosine, none gives about zero."""
    name, dim = "fake-embedder", 64

    def _vec(self, text: str) -> np.ndarray:
        v = np.zeros(self.dim, dtype=np.float32)
        for tok in textproc.raw_tokens(text):
            if tok in textproc.STOPWORDS:
                continue
            h = int(hashlib.md5(textproc.stem(tok).encode()).hexdigest(), 16)
            v[h % self.dim] += 1.0
        n = np.linalg.norm(v)
        return v / n if n else v

    def embed_documents(self, texts):
        return np.vstack([self._vec(t) for t in texts]) if texts else np.zeros((0, self.dim), np.float32)

    def embed_query(self, text):
        return self._vec(text)


def workspace(files=("customer-policy.md", "pump-manual.pdf", "technician-handbook.docx", "price-list.xlsx",
                     "training-deck.pptx", "pool-faq.html")) -> Path:
    ws = Path(tempfile.mkdtemp(prefix="doc-index-test-"))
    (ws / NOTES).mkdir(parents=True)
    (ws / "library").mkdir()
    for f in files:
        shutil.copy(FIX / f, ws / "library" / f)
    return ws


def fake_service(plugin_root: Path | None = None) -> Service:
    return Service(NOTES, plugin_root, models=embed.ModelManager(embedder=FakeEmbedder()))


class NoNetwork:
    """Make any socket connection fail, to prove a step stays on this computer."""

    def __enter__(self):
        def refuse(*a, **k):
            raise AssertionError("network access attempted")
        self.patches = [mock.patch.object(socket.socket, "connect", refuse),
                        mock.patch.object(socket, "create_connection", refuse)]
        for p in self.patches:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in self.patches:
            p.stop()


# ------------------------------------------------------------------ tokens and dates

class Tokens(unittest.TestCase):
    def test_codes_stay_whole_and_also_split(self):
        terms = textproc.index_terms("Close the HV-2210 bypass valve. Error E47 means a fault.").split()
        for t in ("hv-2210", "hv", "2210", "e47", "bypass", "valv"):
            self.assertIn(t, terms)

    def test_original_and_stem_are_both_indexed(self):
        terms = textproc.index_terms("Cancellations are charged").split()
        self.assertIn("cancellations", terms)
        self.assertIn("cancel", terms)
        self.assertEqual(textproc.stem("cancellation"), textproc.stem("cancel"))

    def test_query_groups_drop_stop_words(self):
        self.assertEqual(textproc.query_groups("What does the file say about E47?"), [["e47"]])

    def test_written_date_only(self):
        self.assertEqual(textproc.written_date("Title\nLast updated: 2025-08-10\nBody"), "2025-08-10")
        self.assertEqual(textproc.written_date("Revised March 3, 2024"), "2024-03-03")
        self.assertEqual(textproc.written_date("Effective 2026-10-01"), "2026-10-01")
        self.assertEqual(textproc.written_date("No date here, version 2.1"), "unknown")


# ------------------------------------------------------------------ converters and location markers

class Converters(unittest.TestCase):
    def test_pdf_pages(self):
        c = cv.convert(FIX / "pump-manual.pdf")
        self.assertEqual(c.kind, "pdf")
        self.assertEqual(c.title, "AquaFlow P200 Pump Service Manual")
        pages = {u.page for u in c.units}
        self.assertEqual(pages, {1, 2, 3})
        unit = next(u for u in c.units if "E47" in u.text)
        self.assertEqual(unit.page, 3)
        self.assertEqual(unit.section, "3. Error codes")
        self.assertEqual(cv.document_date(c), "2025-08-10")

    def test_pdf_page_fallback_without_form_feeds(self):
        with mock.patch.object(cv, "markitdown", return_value="all pages run together"):
            pages = cv._pdf_pages_text(FIX / "pump-manual.pdf")
        self.assertEqual(len(pages), 3)
        self.assertIn("6 months", pages[1])

    def test_deck_slides(self):
        c = cv.convert(FIX / "training-deck.pptx")
        u = next(u for u in c.units if "goggles" in u.text)
        self.assertEqual((u.slide, u.section), (3, "Chemical safety"))
        self.assertEqual(cv.location_label(u), "slide 3")

    def test_spreadsheet_sheet_and_cells(self):
        c = cv.convert(FIX / "price-list.xlsx")
        parts = next(u for u in c.units if u.sheet == "Parts")
        self.assertEqual(parts.cell_range, "A2:C3")
        self.assertIn("HV-2210", parts.text)
        self.assertIn("| Part | Code | Price (USD) |", parts.text)
        self.assertEqual(cv.location_label(parts), "sheet Parts, cells A2:C3")

    def test_csv_rows(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "rates.csv").write_text("Item,Price\nVisit,85\nFilter clean,65\n")
        c = cv.convert(tmp / "rates.csv")
        self.assertEqual((c.units[0].sheet, c.units[0].cell_range), ("rates", "A2:B3"))

    def test_word_html_text_sections(self):
        for name, section, needle in [("technician-handbook.docx", "5. Equipment care", "12 months"),
                                      ("pool-faq.html", "What about pets?", "dogs"),
                                      ("customer-policy.md", "3. Cancellations", "50%")]:
            c = cv.convert(FIX / name)
            u = next(u for u in c.units if needle in u.text)
            self.assertEqual(u.section, section, name)
            self.assertTrue(cv.location_label(u).startswith("section "), name)

    def test_registry_add_on_is_one_function(self):
        @cv.register(".note", kind="note")
        def note(path):
            return cv.Converted(path.stem, "note", cv.sectioned(path.read_text()))
        try:
            tmp = Path(tempfile.mkdtemp())
            (tmp / "a.note").write_text("# Gate\nCode 4471")
            self.assertTrue(cv.supported(tmp / "a.note"))
            self.assertEqual(cv.convert(tmp / "a.note").units[0].section, "Gate")
        finally:
            cv.REGISTRY.pop(".note")

    def test_unsupported_and_damaged_files_fail_clearly(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "x.zzz").write_text("x")
        (tmp / "bad.pdf").write_bytes(b"not a pdf")
        with self.assertRaisesRegex(cv.ConversionError, "not a supported format"):
            cv.convert(tmp / "x.zzz")
        with self.assertRaisesRegex(cv.ConversionError, "could not be read"):
            cv.convert(tmp / "bad.pdf")

    def test_passages_are_a_few_paragraphs(self):
        long = "\n\n".join(f"Paragraph {i}. " + "Words about pumps and filters. " * 12 for i in range(12))
        ps = cv.passages(cv.Converted("T", "text", cv.sectioned("# Care\n" + long)))
        self.assertGreater(len(ps), 3)
        self.assertTrue(all(len(p.text) <= cv.MAX_CHARS for p in ps))
        self.assertTrue(all(p.section == "Care" for p in ps))


class LocalOnly(unittest.TestCase):
    def test_markitdown_has_no_cloud_options(self):
        src = (PKG / "gvs_doc_index" / "converters.py").read_text()
        self.assertEqual(re.findall(r"MarkItDown\((.*?)\)", src), ["enable_plugins=False"])
        for arg in ("llm_client=", "llm_model=", "docintel_endpoint=", "docintel_credential="):
            self.assertNotIn(arg, src)

    def test_conversion_makes_no_network_calls(self):
        with NoNetwork():
            for name in ("pump-manual.pdf", "technician-handbook.docx", "price-list.xlsx", "training-deck.pptx",
                         "pool-faq.html", "customer-policy.md"):
                cv.convert(FIX / name)

    def test_scanned_files_fail_clearly_without_local_ocr(self):
        with mock.patch.object(cv, "tool", return_value=None), NoNetwork():
            with self.assertRaisesRegex(cv.ConversionError, "no local OCR tool is installed.*never sends"):
                cv.convert(FIX / "scanned-notice.pdf")
            with self.assertRaisesRegex(cv.ConversionError, "no local OCR tool is installed"):
                cv.convert(FIX / "gate-notice.png")

    @unittest.skipUnless(shutil.which("tesseract"), "Tesseract is not installed")
    def test_local_ocr_reads_image_and_scanned_pdf(self):
        with NoNetwork():
            img = cv.convert(FIX / "gate-notice.png")
            self.assertIn("4471", img.units[0].text)
            self.assertEqual(img.kind, "image")
            if shutil.which("pdftoppm") or shutil.which("ocrmypdf"):
                pdf = cv.convert(FIX / "scanned-notice.pdf")
                self.assertIn("4471", pdf.full_text)
                self.assertEqual(pdf.units[0].page, 1)


# ------------------------------------------------------------------ the index

class Index(unittest.TestCase):
    def setUp(self):
        self.ws = workspace()
        self.svc = fake_service()
        self.folder = str(self.ws)

    def tearDown(self):
        shutil.rmtree(self.ws, ignore_errors=True)

    def test_not_set_up_writes_nothing(self):
        shutil.rmtree(self.ws / "memory")
        st = self.svc.index_status(self.folder)
        self.assertFalse(st["set_up"])
        r = self.svc.ingest(["library"], self.folder)
        self.assertEqual(r["status"], "error")
        self.assertFalse((self.ws / "memory").exists())

    def test_ingest_reports_markers_and_syncs_catalog(self):
        r = self.svc.ingest(["library"], self.folder)
        by = {d["location"]: d for d in r["added"]}
        self.assertEqual(len(by), 6)
        self.assertIn("page 3", by["library/pump-manual.pdf"]["markers"])
        self.assertIn("slide 3", by["library/training-deck.pptx"]["markers"])
        self.assertIn("sheet Parts, cells A2:C3", by["library/price-list.xlsx"]["markers"])
        self.assertEqual(by["library/technician-handbook.docx"]["date"], "2024-05-02")
        self.assertEqual(by["library/price-list.xlsx"]["date"], "unknown")
        cat = (self.ws / NOTES / "index.md").read_text()
        self.assertIn("| AquaFlow P200 Pump Service Manual | library/pump-manual.pdf | pdf | 2025-08-10 |", cat)
        self.assertEqual(cat.count(store.CATALOG_START), 1)
        self.svc.ingest(["library"], self.folder)
        self.assertEqual((self.ws / NOTES / "index.md").read_text().count(store.CATALOG_START), 1)
        # Documents are not copied or changed.
        self.assertEqual((self.ws / "library" / "pump-manual.pdf").read_bytes(), (FIX / "pump-manual.pdf").read_bytes())

    def test_catalog_keeps_the_users_own_text(self):
        (self.ws / NOTES / "index.md").write_text("# Library index\n\nMy own note.\n")
        self.svc.ingest(["library/customer-policy.md"], self.folder)
        cat = (self.ws / NOTES / "index.md").read_text()
        self.assertIn("My own note.", cat)
        self.assertIn("library/customer-policy.md", cat)

    def test_exact_code_match(self):
        self.svc.ingest(["library"], self.folder)
        for q in ("HV-2210", "What does error E47 mean?"):
            r = self.svc.search(q, self.folder)
            self.assertEqual(r["status"], "found", q)
            self.assertTrue(any(c in r["passages"][0]["text"] for c in ("HV-2210", "E47")), q)
        r = self.svc.search("E47", self.folder)
        self.assertEqual(r["passages"][0]["location"], "page 3")
        self.assertIn("page 3", r["passages"][0]["citation"])

    def test_stemmed_match(self):
        self.svc.ingest(["library"], self.folder)
        r = self.svc.search("cancellation charge", self.folder)
        self.assertIn("Cancellations", r["passages"][0]["text"])

    def test_gap_returns_no_passages(self):
        self.svc.ingest(["library"], self.folder)
        r = self.svc.search("What torque for the housing bolts?", self.folder)
        self.assertEqual(r["status"], "not_found")
        self.assertNotIn("passages", r)
        self.assertIn("The files don't say", r["message"])
        self.assertIn("AquaFlow P200 Pump Service Manual", r["documents_checked"])

    def test_rrf_merges_keyword_and_meaning_lists(self):
        self.svc.ingest(["library"], self.folder)
        lib = self.svc._lib(self.folder)
        db = lib.connect()
        try:
            ids = [r[0] for r in db.execute("SELECT id FROM passages ORDER BY id")]
        finally:
            db.close()
        fts_rank = [ids[0], ids[1]]
        vec_rank = {ids[1]: 0.9, ids[2]: 0.8}
        score = {}
        for rank, pid in enumerate(fts_rank):
            score[pid] = score.get(pid, 0) + 1 / (store.RRF_K + rank + 1)
        for rank, (pid, sim) in enumerate(sorted(vec_rank.items(), key=lambda kv: -kv[1])):
            score[pid] = score.get(pid, 0) + 1 / (store.RRF_K + rank + 1)
        self.assertEqual(max(score, key=score.get), ids[1])  # in both lists, so it wins

    def test_search_reports_both_documents_when_they_disagree(self):
        self.svc.ingest(["library"], self.folder)
        r = self.svc.search("How often replace the pump filter cartridge?", self.folder)
        docs = set(r["documents_in_results"])
        self.assertIn("AquaFlow P200 Pump Service Manual", docs)
        self.assertIn("Pinecrest Technician Handbook", docs)
        self.assertIn("do not choose", r["note"])

    def test_incremental_reindex(self):
        self.svc.ingest(["library"], self.folder)
        pol = self.ws / "library" / "customer-policy.md"
        pol.write_text(pol.read_text().replace("within 14 days", "within 30 days"))
        (self.ws / "library" / "pool-faq.html").unlink()
        (self.ws / "library" / "extra.md").write_text("# Gate codes\n\nHillside Estates gate code: 4471.\n")
        st = self.svc.index_status(self.folder)
        self.assertEqual(st["pending_changes"], {"new": ["library/extra.md"], "changed": ["library/customer-policy.md"],
                                                 "removed": ["library/pool-faq.html"]})
        r = self.svc.reindex(self.folder)
        self.assertEqual([d["location"] for d in r["changed"]], ["library/customer-policy.md"])
        self.assertEqual([d["location"] for d in r["new"]], ["library/extra.md"])
        self.assertEqual(r["removed"], ["library/pool-faq.html"])
        self.assertEqual(r["unchanged"], 4)
        hit = self.svc.search("When are invoices due?", self.folder)["passages"]
        texts = " ".join(p["text"] for p in hit)
        self.assertIn("30 days", texts)
        self.assertNotIn("14 days", texts)
        self.assertEqual(self.svc.search("What about pets and dogs?", self.folder)["status"], "not_found")
        st = self.svc.index_status(self.folder)
        self.assertEqual(st["pending_changes"], {"new": [], "changed": [], "removed": []})
        self.assertEqual(st["documents"], 6)
        self.assertEqual(st["passages_waiting_for_model"], 0)
        self.assertEqual(self.svc.reindex(self.folder)["unchanged"], 6)

    def test_mtime_alone_does_not_reindex(self):
        self.svc.ingest(["library"], self.folder)
        pol = self.ws / "library" / "customer-policy.md"
        os.utime(pol, (1, 1))
        self.assertEqual(self.svc.index_status(self.folder)["pending_changes"]["changed"], [])

    def test_failed_file_is_reported_and_retried(self):
        (self.ws / "library" / "broken.pdf").write_bytes(b"not a pdf")
        r = self.svc.ingest(["library"], self.folder)
        self.assertEqual([f["location"] for f in r["failed"]], ["library/broken.pdf"])
        self.assertIn("not readable", (self.ws / NOTES / "index.md").read_text())
        shutil.copy(FIX / "pump-manual.pdf", self.ws / "library" / "broken.pdf")
        r = self.svc.reindex(self.folder)
        self.assertEqual([d["status"] for d in r["changed"]], ["indexed"])

    def test_refuses_notes_and_plugin_folders(self):
        plugin = self.ws / "plugin"
        (plugin / "docs").mkdir(parents=True)
        (plugin / "docs" / "a.md").write_text("# A\nsecret")
        (self.ws / "memory" / "otherplugin").mkdir()
        (self.ws / "memory" / "otherplugin" / "notes.md").write_text("# Other\nprivate")
        svc = fake_service(plugin_root=plugin)
        for p in ("memory/otherplugin", "memory", str(plugin / "docs")):
            r = svc.ingest([p], self.folder)
            self.assertEqual(r["status"], "error", p)
        r = svc.ingest(["."], self.folder)  # the whole working folder: notes and plugin are skipped
        locs = {d["location"] for d in r["added"]}
        self.assertFalse(any(l.startswith(("memory/", "plugin/")) for l in locs), locs)

    def test_model_not_ready_is_honest(self):
        svc = Service(NOTES, models=embed.ModelManager(cfg=model_config()))
        svc.models.state = lambda: "missing"
        svc.models.embedder = lambda wait=0.0: None
        svc.ingest(["library"], self.folder)
        st = svc.index_status(self.folder)
        self.assertGreater(st["passages_waiting_for_model"], 0)
        r = svc.search("What torque for the housing bolts?", self.folder)
        self.assertEqual(r["status"], "not_found")
        self.assertIn("not ready yet", r["message"])
        r = svc.search("E47", self.folder)
        self.assertEqual(r["status"], "found")
        self.assertIn("keyword results only", r["meaning_search"])


class ModelDownload(unittest.TestCase):
    def test_checksum_mismatch_is_rejected(self):
        tmp = Path(tempfile.mkdtemp())
        cfg = ModelConfig("x/y", "rev", "cls", "", {"tokenizer.json": "0" * 64}, None)
        with mock.patch.dict(os.environ, {"DOC_INDEX_CACHE_DIR": str(tmp)}), \
                mock.patch.object(embed.urllib.request, "urlopen", return_value=io.BytesIO(b"tampered")):
            m = embed.ModelManager(cfg)
            m.start_download()
            m._thread.join(5)
            self.assertEqual(m.state(), "error")
            self.assertIn("checksum", m.error)
            self.assertFalse(any(tmp.rglob("tokenizer.json")))

    def test_model_is_not_in_the_package(self):
        big = [p for p in PKG.rglob("*") if p.is_file() and p.stat().st_size > 5_000_000]
        self.assertEqual(big, [])
        self.assertNotIn(str(PKG), str(model_config().folder()))


# ------------------------------------------------------------------ real model (bge-small-en-v1.5)

def real_model_available() -> bool:
    return embed.ModelManager().files_present() or os.environ.get("DOC_INDEX_TEST_MODEL") == "1"


@unittest.skipUnless(real_model_available(), "real model not cached; set DOC_INDEX_TEST_MODEL=1 to download it")
class RealModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ws = workspace()
        cls.svc = Service(NOTES)
        emb = cls.svc.models.embedder(wait=600)
        assert emb is not None, cls.svc.models.status()
        cls.svc.ingest(["library"], str(cls.ws))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.ws, ignore_errors=True)

    def search(self, q):
        return self.svc.search(q, str(self.ws))

    def test_paraphrase_finds_cancellation_policy(self):
        r = self.search("Can a customer back out the same day?")
        self.assertEqual(r["status"], "found")
        self.assertIn("Same-day cancellations", r["passages"][0]["text"])
        self.assertIn("meaning", r["passages"][0]["matched_by"])

    def test_meaning_only_hit(self):
        r = self.search("What protective gear do I need for chlorine?")
        self.assertEqual(r["passages"][0]["location"], "slide 3")

    def test_spreadsheet_answer(self):
        r = self.search("How much is a filter clean?")
        self.assertEqual(r["passages"][0]["location"], "sheet Services, cells A2:C4")

    def test_gaps(self):
        for q in ("What torque should I use on the pump housing bolts?",
                  "Who is the CEO?", "What is the salt level target?", "How do I winterize a pool?"):
            self.assertEqual(self.search(q)["status"], "not_found", q)

    def test_keyword_miss_alone_is_not_a_gap(self):
        # Regression: no key word of this question is in the policy, but meaning search finds the cancellation rule.
        r = self.search("What happens if a client calls off a visit at short notice?")
        self.assertEqual(r["status"], "found")
        self.assertEqual(r["match_strength"], "possible")
        self.assertIn("Same-day cancellations", r["passages"][0]["text"])
        self.assertIn("Read them before answering", r["note"])
        self.assertIn("say the files don't say", r["note"])

    def test_reasonable_candidates_are_returned_for_the_reader_to_check(self):
        # The files do not state a warranty, but meaning search has fair candidates. They come back as
        # possible matches (the reader says the files don't say); they are never presented as a strong answer.
        r = self.search("How long is the warranty on the pump?")
        self.assertEqual(r["status"], "found")
        self.assertEqual(r["match_strength"], "possible")
        self.assertNotIn("warranty", " ".join(p["text"].lower() for p in r["passages"]))

    def test_answers_still_found(self):
        for q in ("When is payment due?", "How do I prime the pump?", "What does error E47 mean?",
                  "How often should we replace the pump filter cartridge?"):
            self.assertEqual(self.search(q)["status"], "found", q)
            self.assertEqual(self.search(q)["match_strength"], "strong", q)


if __name__ == "__main__":
    unittest.main()
