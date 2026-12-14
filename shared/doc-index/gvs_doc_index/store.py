"""The library index: one SQLite file in the user's notes folder.

Tables: documents (one row per file, with a content hash), passages (text plus citation metadata),
passages_fts (FTS5 over our code-preserving token stream, ranked with bm25) and passages_vec
(sqlite-vec, cosine distance). Documents stay where the user keeps them; nothing is copied.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import os
import sqlite3
from pathlib import Path

import numpy as np
import sqlite_vec

from . import converters as cv
from .embed import ModelManager
from .textproc import fts_query, index_terms, is_code, query_groups

SCHEMA_VERSION = "1"
RRF_K = 60
CANDIDATES = 30
# Calibrated on bge-small-en-v1.5 with the invented fixtures (see tests). Cosine similarity alone does
# not separate answers from near misses well (paraphrases about 0.64-0.67, unrelated questions on the
# same topic up to about 0.69), so the gap rule in `_answerable` combines it with key-word overlap.
SIM_STRONG = 0.75     # a close match by meaning on its own
SIM_FLOOR = 0.60      # a fair match by meaning; meaning-only passages below this are not returned
MAX_FILE_BYTES = 200 * 1024 * 1024

CATALOG_START = "<!-- doc-index:catalog:start (kept in sync by the connector; edits here are replaced) -->"
CATALOG_END = "<!-- doc-index:catalog:end -->"
CATALOG_HEAD = "| Title | Location | Kind | Last updated | Sections |\n| --- | --- | --- | --- | --- |"


class NotSetUp(Exception):
    pass


class Refused(Exception):
    pass


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _cell(s: str) -> str:
    return str(s).replace("|", "/").replace("\n", " ")


class Library:
    def __init__(self, workspace: Path, notes_dir: str, models: ModelManager,
                 protected: list[Path] | None = None, db_name: str = "library.sqlite",
                 catalog_name: str | None = "index.md"):
        self.workspace = workspace.expanduser().resolve()
        self.notes = self.workspace / notes_dir
        self.notes_rel = notes_dir
        self.models = models
        self.db_path = self.notes / db_name
        self.catalog = self.notes / catalog_name if catalog_name else None
        self.protected = [p.resolve() for p in (protected or [])]

    # ------------------------------------------------------------ connection and schema

    def require_setup(self) -> None:
        if not self.notes.is_dir():
            raise NotSetUp(f"The notes folder {self.notes_rel}/ does not exist in {self.workspace}. "
                           "Run setup first (it asks before creating anything).")

    def connect(self) -> sqlite3.Connection:
        self.require_setup()
        db = sqlite3.connect(self.db_path, timeout=30)
        db.row_factory = sqlite3.Row
        db.enable_load_extension(True)
        sqlite_vec.load(db)
        db.enable_load_extension(False)
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS sources (location TEXT PRIMARY KEY, added TEXT);
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY, location TEXT UNIQUE NOT NULL, title TEXT, kind TEXT,
            doc_date TEXT, sections TEXT, sha256 TEXT, size INTEGER, mtime REAL,
            indexed_at TEXT, status TEXT, error TEXT, notes TEXT);
        CREATE TABLE IF NOT EXISTS passages (
            id INTEGER PRIMARY KEY, doc_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            seq INTEGER, text TEXT, terms TEXT, location TEXT, page INTEGER, slide INTEGER, sheet TEXT,
            cell_range TEXT, section TEXT, embedded INTEGER DEFAULT 0);
        CREATE VIRTUAL TABLE IF NOT EXISTS passages_fts USING fts5(
            terms, tokenize = "unicode61 remove_diacritics 2 tokenchars '-_.'");
        """)
        db.execute("INSERT OR IGNORE INTO meta VALUES ('schema', ?)", (SCHEMA_VERSION,))
        return db

    def _vec_ready(self, db: sqlite3.Connection, emb) -> None:
        """Create (or rebuild for a different model) the vector table for this embedder."""
        meta = dict(db.execute("SELECT key, value FROM meta").fetchall())
        if meta.get("vec_model") == emb.name and meta.get("vec_dim") == str(emb.dim):
            return
        db.execute("DROP TABLE IF EXISTS passages_vec")
        db.execute(f"CREATE VIRTUAL TABLE passages_vec USING vec0(embedding float[{emb.dim}] distance_metric=cosine)")
        db.execute("UPDATE passages SET embedded = 0")
        db.execute("INSERT OR REPLACE INTO meta VALUES ('vec_model', ?), ('vec_dim', ?)", (emb.name, str(emb.dim)))
        db.commit()

    def embed_pending(self, db: sqlite3.Connection, wait: float = 0.0) -> int:
        emb = self.models.embedder(wait=wait)
        if emb is None:
            return 0
        self._vec_ready(db, emb)
        rows = db.execute("""SELECT p.id, p.text, p.section, d.title FROM passages p JOIN documents d
                             ON d.id = p.doc_id WHERE p.embedded = 0""").fetchall()
        for i in range(0, len(rows), 64):
            batch = rows[i:i + 64]
            vecs = emb.embed_documents([self._context(r["title"], r["section"], r["text"]) for r in batch])
            for r, v in zip(batch, vecs):
                db.execute("DELETE FROM passages_vec WHERE rowid = ?", (r["id"],))
                db.execute("INSERT INTO passages_vec(rowid, embedding) VALUES (?, ?)",
                           (r["id"], np.asarray(v, dtype=np.float32).tobytes()))
                db.execute("UPDATE passages SET embedded = 1 WHERE id = ?", (r["id"],))
            db.commit()
        return len(rows)

    @staticmethod
    def _context(title: str, section: str | None, text: str) -> str:
        return f"{title}. {section}.\n{text}" if section else f"{title}.\n{text}"

    # ------------------------------------------------------------ paths

    def _resolve(self, given: str) -> Path:
        p = Path(given).expanduser()
        p = (p if p.is_absolute() else self.workspace / p).resolve()
        if p == self.workspace / "memory" or (self.workspace / "memory") in p.parents:
            raise Refused(f"{given} is inside the notes folder (memory/), which holds plugin notes, not documents.")
        for prot in self.protected:
            if p == prot or prot in p.parents:
                raise Refused(f"{given} is inside the plugin's own folder.")
        return p

    def _location(self, p: Path) -> str:
        try:
            return p.relative_to(self.workspace).as_posix()
        except ValueError:
            return p.as_posix()

    def _abs(self, location: str) -> Path:
        p = Path(location)
        return p if p.is_absolute() else self.workspace / p

    def _walk(self, root: Path) -> list[Path]:
        if root.is_file():
            return [root]
        out = []
        for dirpath, dirnames, filenames in os.walk(root):
            d = Path(dirpath)
            dirnames[:] = sorted(n for n in dirnames if not n.startswith(".")
                                 and not (d / n).resolve() == self.workspace / "memory"
                                 and not any((d / n).resolve() == pr for pr in self.protected))
            for f in sorted(filenames):
                if f.startswith((".", "~$")):
                    continue
                fp = d / f
                if cv.supported(fp):
                    out.append(fp)
        return out

    def _files_in_sources(self, db) -> dict[str, Path]:
        files = {}
        for (loc,) in db.execute("SELECT location FROM sources").fetchall():
            root = self._abs(loc)
            if root.exists():
                for f in self._walk(root):
                    files[self._location(f.resolve())] = f
        return files

    # ------------------------------------------------------------ indexing

    def _index_file(self, db, f: Path, location: str) -> dict:
        st = f.stat()
        digest = sha256(f)
        row = db.execute("SELECT id, sha256, status FROM documents WHERE location = ?", (location,)).fetchone()
        if row and row["sha256"] == digest and row["status"] == "indexed":
            return {"location": location, "status": "unchanged"}
        if row:
            self._delete_doc(db, row["id"])
        base = {"location": location, "sha256": digest, "size": st.st_size, "mtime": st.st_mtime,
                "indexed_at": now()}
        try:
            if st.st_size > MAX_FILE_BYTES:
                raise cv.ConversionError("is larger than 200 MB, so it was skipped.")
            conv = cv.convert(f)
        except cv.ConversionError as exc:
            db.execute("""INSERT INTO documents(location, title, kind, sha256, size, mtime, indexed_at, status, error)
                          VALUES (:location, :title, :kind, :sha256, :size, :mtime, :indexed_at, 'failed', :error)""",
                       {**base, "title": f.stem, "kind": cv.REGISTRY.get(f.suffix.lower(), ("unknown",))[0],
                        "error": f"{f.name} {exc}"})
            return {"location": location, "status": "failed", "error": f"{f.name} {exc}"}
        secs = cv.sections_of(conv)
        cur = db.execute("""INSERT INTO documents(location, title, kind, doc_date, sections, sha256, size, mtime,
                            indexed_at, status, notes) VALUES (:location, :title, :kind, :doc_date, :sections,
                            :sha256, :size, :mtime, :indexed_at, 'indexed', :notes)""",
                         {**base, "title": conv.title, "kind": conv.kind, "doc_date": cv.document_date(conv),
                          "sections": "\n".join(secs), "notes": "\n".join(conv.notes)})
        doc_id = cur.lastrowid
        ps = cv.passages(conv)
        for i, p in enumerate(ps):
            terms = index_terms(self._context(conv.title, p.section, p.text))
            pc = db.execute("""INSERT INTO passages(doc_id, seq, text, terms, location, page, slide, sheet, cell_range,
                               section) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                            (doc_id, i, p.text, terms, p.location, p.page, p.slide, p.sheet, p.cell_range, p.section))
            db.execute("INSERT INTO passages_fts(rowid, terms) VALUES (?, ?)", (pc.lastrowid, terms))
        markers = list(dict.fromkeys(p.location for p in ps))
        return {"location": location, "status": "indexed", "title": conv.title, "kind": conv.kind,
                "date": cv.document_date(conv), "sections": secs, "passages": len(ps),
                "markers": markers[:12], **({"notes": conv.notes} if conv.notes else {})}

    def _delete_doc(self, db, doc_id: int) -> None:
        ids = [r[0] for r in db.execute("SELECT id FROM passages WHERE doc_id = ?", (doc_id,))]
        has_vec = db.execute("SELECT 1 FROM sqlite_master WHERE name = 'passages_vec'").fetchone()
        for pid in ids:
            db.execute("DELETE FROM passages_fts WHERE rowid = ?", (pid,))
            if has_vec:
                db.execute("DELETE FROM passages_vec WHERE rowid = ?", (pid,))
        db.execute("DELETE FROM passages WHERE doc_id = ?", (doc_id,))
        db.execute("DELETE FROM documents WHERE id = ?", (doc_id,))

    def ingest(self, paths: list[str]) -> dict:
        db = self.connect()
        try:
            results, missing = [], []
            for given in paths:
                p = self._resolve(given)
                if not p.exists():
                    missing.append(given)
                    continue
                db.execute("INSERT OR IGNORE INTO sources VALUES (?, ?)", (self._location(p), now()))
                files = self._walk(p)
                if p.is_file() and not cv.supported(p):
                    results.append({"location": self._location(p), "status": "failed",
                                    "error": f"{p.name}: {p.suffix or 'this'} format is not supported."})
                for f in files:
                    results.append(self._index_file(db, f, self._location(f.resolve())))
                db.commit()
            db.execute("INSERT OR REPLACE INTO meta VALUES ('last_indexed', ?)", (now(),))
            db.commit()
            embedded = self.embed_pending(db, wait=20)
            self.sync_catalog(db)
            return {"added": [r for r in results if r["status"] == "indexed"],
                    "unchanged": [r["location"] for r in results if r["status"] == "unchanged"],
                    "failed": [r for r in results if r["status"] == "failed"],
                    "not_found": missing, "model": self.models.status(),
                    "meaning_search": "ready" if embedded or self._all_embedded(db) else "pending",
                    **({"catalog": self._location(self.catalog)} if self.catalog else {})}
        finally:
            db.close()

    def _all_embedded(self, db) -> bool:
        return not db.execute("SELECT 1 FROM passages WHERE embedded = 0 LIMIT 1").fetchone()

    def _scan(self, db) -> dict:
        files = self._files_in_sources(db)
        docs = {r["location"]: r for r in db.execute("SELECT location, sha256, status FROM documents")}
        new = [loc for loc in files if loc not in docs]
        removed = [loc for loc in docs if loc not in files]
        changed = [loc for loc, f in files.items() if loc in docs and docs[loc]["sha256"] != sha256(f)]
        retry = [loc for loc, r in docs.items() if r["status"] == "failed" and loc in files and loc not in changed]
        return {"files": files, "new": new, "changed": changed, "removed": removed, "retry": retry}

    def reindex(self) -> dict:
        db = self.connect()
        try:
            s = self._scan(db)
            for loc in s["removed"]:
                row = db.execute("SELECT id FROM documents WHERE location = ?", (loc,)).fetchone()
                self._delete_doc(db, row["id"])
            results = [self._index_file(db, s["files"][loc], loc) for loc in s["new"] + s["changed"] + s["retry"]]
            db.execute("INSERT OR REPLACE INTO meta VALUES ('last_indexed', ?)", (now(),))
            db.commit()
            self.embed_pending(db, wait=20)
            self.sync_catalog(db)
            done = {r["location"]: r for r in results}
            return {"new": [done[l] for l in s["new"]], "changed": [done[l] for l in s["changed"]],
                    "removed": s["removed"], "retried": [done[l] for l in s["retry"]],
                    "unchanged": len(s["files"]) - len(results), "model": self.models.status()}
        finally:
            db.close()

    # ------------------------------------------------------------ status and catalog

    def status(self) -> dict:
        base = {"notes_folder": self.notes_rel, "workspace": str(self.workspace), "model": None,
                "ocr": cv.ocr_status()}
        self.models.start_download()
        base["model"] = self.models.status()
        if not self.notes.is_dir():
            return {**base, "set_up": False,
                    "message": f"Not set up here: {self.notes_rel}/ does not exist. Run setup first."}
        db = self.connect()
        try:
            self.embed_pending(db)
            q = lambda sql: db.execute(sql).fetchone()[0]
            s = self._scan(db)
            failed = [{"location": r["location"], "error": r["error"]}
                      for r in db.execute("SELECT location, error FROM documents WHERE status = 'failed'")]
            meta = dict(db.execute("SELECT key, value FROM meta").fetchall())
            return {**base, "set_up": True, "index_file": self._location(self.db_path),
                    "sources": [r[0] for r in db.execute("SELECT location FROM sources")],
                    "documents": q("SELECT count(*) FROM documents WHERE status = 'indexed'"),
                    "passages": q("SELECT count(*) FROM passages"),
                    "passages_waiting_for_model": q("SELECT count(*) FROM passages WHERE embedded = 0"),
                    "failed": failed, "last_indexed": meta.get("last_indexed"),
                    "pending_changes": {"new": s["new"], "changed": s["changed"], "removed": s["removed"]}}
        finally:
            db.close()

    def sync_catalog(self, db) -> None:
        if self.catalog is None:
            return
        rows = []
        for r in db.execute("SELECT * FROM documents ORDER BY title COLLATE NOCASE"):
            if r["status"] == "indexed":
                secs = ", ".join((r["sections"] or "").splitlines()[:6]) or "-"
                rows.append(f"| {_cell(r['title'])} | {_cell(r['location'])} | {r['kind']} | {r['doc_date']} | {_cell(secs)} |")
            else:
                rows.append(f"| {_cell(r['title'])} | {_cell(r['location'])} | {r['kind']} | unknown | not readable: {_cell(r['error'])} |")
        block = "\n".join([CATALOG_START, CATALOG_HEAD, *rows, CATALOG_END])
        text = self.catalog.read_text(encoding="utf-8") if self.catalog.exists() else "# Library index\n"
        if CATALOG_START in text and CATALOG_END in text:
            head, rest = text.split(CATALOG_START, 1)
            text = head + block + rest.split(CATALOG_END, 1)[1]
        else:
            text = text.rstrip("\n") + "\n\n" + block + "\n"
        self.catalog.write_text(text, encoding="utf-8")

    # ------------------------------------------------------------ search

    @staticmethod
    def _specific(db, groups) -> list:
        """Drop key words that appear in more than half of the documents (with three or more documents), such
        as the office's own name: they say nothing about whether the library answers the question."""
        total = db.execute("SELECT count(*) FROM documents WHERE status = 'indexed'").fetchone()[0]
        if total < 3:
            return groups
        keep = []
        for g in groups:
            n = db.execute("""SELECT count(DISTINCT doc_id) FROM passages WHERE id IN
                              (SELECT rowid FROM passages_fts WHERE passages_fts MATCH ?)""",
                           (fts_query([g]),)).fetchone()[0]
            if n * 2 <= total or is_code(g[0]):
                keep.append(g)
        return keep

    def _answerable(self, db, groups, candidates, sims) -> bool:
        """The gap rule. A passage counts as a possible answer when it holds an exact code from the question,
        or is a close match by meaning, or matches at least half of the question's specific key words (two
        or more of them, or one with a fair match by meaning), or is a fair match by meaning that shares two
        key words. If no passage counts, the files don't say."""
        specific = self._specific(db, groups)
        for pid in candidates:
            row = db.execute("SELECT terms FROM passages WHERE id = ?", (pid,)).fetchone()
            terms = set(row[0].split()) if row else set()
            hit = [g for g in specific if any(t in terms for t in g)]
            sim = sims.get(pid, 0.0)
            half = bool(hit) and len(hit) * 2 >= len(groups)
            if (half and (len(hit) >= 2 or sim >= SIM_FLOOR)) or any(is_code(g[0]) for g in hit) \
                    or sim >= SIM_STRONG or (sim >= SIM_FLOOR and len(hit) >= 2):
                return True
        return False

    def search(self, query: str, top_k: int = 6) -> dict:
        top_k = max(1, min(int(top_k or 6), 10))
        db = self.connect()
        try:
            emb = self.models.embedder(wait=20)
            if emb is not None:
                self.embed_pending(db)
            groups = query_groups(query)
            docs = [r[0] for r in db.execute("SELECT title FROM documents WHERE status = 'indexed' ORDER BY title")]
            if not docs:
                return {"status": "empty", "message": "The library has no documents yet. Ingest some first."}
            fts = []
            if groups:
                fts = [r[0] for r in db.execute("""SELECT rowid, bm25(passages_fts) AS s FROM passages_fts
                                                   WHERE passages_fts MATCH ? ORDER BY s LIMIT ?""",
                                                (fts_query(groups), CANDIDATES))]
            sims = {}
            if emb is not None and db.execute("SELECT 1 FROM sqlite_master WHERE name='passages_vec'").fetchone():
                qv = np.asarray(emb.embed_query(query), dtype=np.float32).tobytes()
                for r in db.execute("SELECT rowid, distance FROM passages_vec WHERE embedding MATCH ? AND k = ?",
                                    (qv, CANDIDATES)):
                    sims[r["rowid"]] = 1.0 - float(r["distance"])
            meaning_ready = emb is not None
            strong = self._answerable(db, groups, set(fts) | set(sims), sims)
            # A keyword miss alone never ends in "the files don't say": when meaning search has reasonable
            # candidates, hand them back as possible matches for the reader to check first.
            if not strong and max(sims.values(), default=0.0) < SIM_FLOOR:
                msg = ("The files don't say. Tell the user so in those words and name the documents checked; do not guess or "
                       "add a number. No passage matched enough of the question's key words, and the closest "
                       "passages by meaning were weak.")
                if not meaning_ready:
                    msg += (" Meaning search is not ready yet (the search model is still downloading), "
                            "so a reworded match could be missed; try again in a few minutes.")
                return {"status": "not_found", "message": msg, "documents_checked": docs,
                        "search": {"keyword": True, "meaning": meaning_ready}}
            score: dict[int, float] = {}
            for rank, pid in enumerate(fts):
                score[pid] = score.get(pid, 0) + 1 / (RRF_K + rank + 1)
            for rank, (pid, sim) in enumerate(sorted(sims.items(), key=lambda kv: -kv[1])):
                if sim >= SIM_FLOOR:
                    score[pid] = score.get(pid, 0) + 1 / (RRF_K + rank + 1)
            if not strong:  # possible matches come from meaning search only
                score = {k: v for k, v in score.items() if sims.get(k, 0.0) >= SIM_FLOOR}
            ids = sorted(score, key=lambda k: -score[k])[:top_k]
            out = []
            fts_set = set(fts)
            for rank, pid in enumerate(ids, 1):
                r = db.execute("""SELECT p.*, d.title, d.location AS path, d.kind, d.doc_date FROM passages p
                                  JOIN documents d ON d.id = p.doc_id WHERE p.id = ?""", (pid,)).fetchone()
                close = sims.get(pid, 0) >= SIM_FLOOR
                how = "keyword and meaning" if pid in fts_set and close else "keyword" if pid in fts_set else "meaning"
                cite = f"{r['title']} ({r['path']}), {r['location']}"
                if r["section"] and not r["location"].startswith("section"):
                    cite += f", {r['section']}"
                item = {"rank": rank, "citation": cite, "document": r["title"], "path": r["path"],
                        "kind": r["kind"], "document_date": r["doc_date"], "location": r["location"],
                        "section": r["section"], "matched_by": how, "text": r["text"]}
                if pid in sims:
                    item["meaning_score"] = round(sims[pid], 3)
                out.append(item)
            titles = sorted({o["document"] for o in out})
            res = {"status": "found", "match_strength": "strong" if strong else "possible",
                   "passages": out, "documents_in_results": titles,
                   "search": {"keyword": True, "meaning": meaning_ready},
                   "note": ("Answer only from these passages and cite them. If they do not answer the question, "
                            "say the files don't say. If passages from different documents disagree, show both "
                            "with their documents and dates, and do not choose: give no hint of a preference and do not say which is newer, better, more specific or more "
                            "likely right; the user decides.")}
            if not strong:
                res["note"] = ("Possible matches only: no key word of the question matched, so these are the closest "
                               "passages by meaning. Read them before answering. If they do not answer the question, "
                               "say the files don't say, in those words, and name the documents checked; do not "
                               "stretch a nearby passage into an answer. If one does answer it, cite it.")
            if not meaning_ready:
                res["meaning_search"] = "not ready yet (model downloading); keyword results only"
            return res
        finally:
            db.close()
