"""Text helpers: the keyword token step for FTS5, stop words, written dates and headings.

SQLite's built-in `porter` tokenizer replaces each word with its stem and splits `HV-2210` at the
hyphen, so exact codes would not match. Instead we turn passage text into a token stream before
FTS5 sees it: every token keeps its original form (codes such as `hv-2210`, `e47`, `3.5`), followed by
its Porter stem and, for joined codes, its parts. The FTS5 table uses `unicode61` with `-`, `_` and `.`
as token characters, so it keeps each of our tokens whole.
"""
from __future__ import annotations

import datetime as dt
import re

import snowballstemmer

_STEM = snowballstemmer.stemmer("porter")
TOKEN_RE = re.compile(r"[^\W_]+(?:[-_.][^\W_]+)*", re.UNICODE)
JOINERS = re.compile(r"[-_.]")

STOPWORDS = frozenset("""
a about above after again against all am an and any are as at be because been before being below
between both but by can could did do does doing down during each few for from further had has have
having he her here hers herself him himself his how i if in into is it its itself just me more most
my myself no nor not now of off on once only or other our ours ourselves out over own same she should
so some such than that the their theirs them themselves then there these they this those through to
too under until up very was we were what when where which while who whom why will with would you your
yours yourself yourselves us says say said tell files file document documents library cite source
please show find give get according
""".split())


def stem(word: str) -> str:
    return _STEM.stemWord(word)


def raw_tokens(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text)]


def is_code(tok: str) -> bool:
    """A code-like token: mixes letters and digits, or joins parts with - _ . (HV-2210, E47, 3.5)."""
    return bool(re.search(r"\d", tok) and re.search(r"[^\W\d_]", tok)) or bool(JOINERS.search(tok))


def expand(tok: str) -> list[str]:
    """The original token, then its stem and (for joined codes) its parts and their stems."""
    out = [tok]
    parts = [p for p in JOINERS.split(tok) if p] if JOINERS.search(tok) else []
    for p in [tok] + parts:
        if p not in out:
            out.append(p)
        if p.isalpha():
            s = stem(p)
            if s and s not in out:
                out.append(s)
    return out


def index_terms(text: str) -> str:
    """The token stream stored in the FTS5 column for one passage."""
    return " ".join(t for tok in raw_tokens(text) for t in expand(tok))


def query_groups(query: str) -> list[list[str]]:
    """One group per meaningful query word: [original, stem...]. Stop words are dropped."""
    groups, seen = [], set()
    for tok in raw_tokens(query):
        if tok in STOPWORDS or tok in seen or (len(tok) < 2 and not tok.isdigit()):
            continue
        seen.add(tok)
        g = [tok]
        if tok.isalpha():
            s = stem(tok)
            if s != tok:
                g.append(s)
        groups.append(g)
    return groups


def fts_query(groups: list[list[str]]) -> str:
    def q(t: str) -> str:
        return '"' + t.replace('"', '""') + '"'
    return " OR ".join("(" + " OR ".join(q(t) for t in g) + ")" for g in groups)


# ------------------------------------------------------------------ dates written in a document

MONTHS = {m: i for i, m in enumerate(
    "january february march april may june july august september october november december".split(), 1)}
MONTHS.update({m[:3]: i for m, i in list(MONTHS.items())})
MONTHS["sept"] = 9
_MON = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_DATE = (r"(?P<iso>\d{4}-\d{1,2}-\d{1,2})|(?P<mdy>" + _MON + r"\.?\s+\d{1,2},?\s+\d{4})|(?P<dmy>\d{1,2}\s+" + _MON +
         r"\.?,?\s+\d{4})|(?P<us>\d{1,2}/\d{1,2}/\d{4})")
_LABEL = r"(?:last\s+updated|last\s+revised|updated|revised|revision\s+date|effective(?:\s+date)?|issued|date)"
DATE_RE = re.compile(_LABEL + r"\s*(?:on)?\s*[:\-]?\s*\**\s*(?:" + _DATE + r")", re.I)


def _norm(m: re.Match) -> str | None:
    try:
        if m.group("iso"):
            y, mo, d = (int(x) for x in m.group("iso").split("-"))
        elif m.group("us"):
            mo, d, y = (int(x) for x in m.group("us").split("/"))
        else:
            txt = (m.group("mdy") or m.group("dmy")).replace(",", " ").replace(".", " ")
            parts = txt.split()
            if m.group("mdy"):
                mo, d, y = MONTHS[parts[0].lower()], int(parts[1]), int(parts[2])
            else:
                d, mo, y = int(parts[0]), MONTHS[parts[1].lower()], int(parts[2])
        return dt.date(y, mo, d).isoformat()
    except (ValueError, KeyError):
        return None


def written_date(text: str) -> str:
    """The last-updated date written in the document, as YYYY-MM-DD, or 'unknown'. No file-date fallback."""
    for m in DATE_RE.finditer(text):
        iso = _norm(m)
        if iso:
            return iso
    return "unknown"


# ------------------------------------------------------------------ headings

MD_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
NUMBERED_HEADING = re.compile(r"^(?:section\s+)?\d+(?:\.\d+)*\.?\s+[^\W\d_].{0,70}$", re.I)


def heading_of(line: str) -> str | None:
    """A heading for Markdown-like text: `# Title`, or a short numbered line such as `3. Cancellations`."""
    s = line.strip()
    m = MD_HEADING.match(s)
    if m:
        return m.group(2).strip().strip("*").strip()
    if NUMBERED_HEADING.match(s) and not s.endswith((".", ":", ";", ",")) and len(s.split()) <= 8:
        return s
    return None
