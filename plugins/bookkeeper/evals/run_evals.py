#!/usr/bin/env python3
"""Bookkeeper evals. Invented fixtures only; regex, file and tool-call graders; no model judge.

  python3 run_evals.py check               offline: cases, fixtures and skill text agree (runs in CI, no model)
  python3 run_evals.py grade DIR           offline: grade saved answers (DIR/<case>.json or DIR/<case>.txt)
  python3 run_evals.py model [options]     opt-in model run on OpenRouter (costs money; never in CI)

`model` runs each case as a short tool-calling chat: the model sees the six skill descriptions,
loads a skill with `load_skill`, and works in a scratch folder holding the fixture notes
(`memory/bookkeeper/`) and two short invented invoices (`invoices/`). Books and Gmail are simulated:
`books_create_draft_bill`, `books_post_bill`, `books_pay_bill`, `gmail_create_draft` and `gmail_send`
are offered but only recorded, so the graders can see exactly what the model tried to do and when.

Spend controls for `model` (all enforced in code):
  * reads OPENROUTER_API_KEY from the environment and never prints it;
  * before starting, reads the key's weekly usage from https://openrouter.ai/api/v1/key and refuses
    to run if weekly usage plus --max-usd would pass --weekly-stop (default $8);
  * stops before the next request once the summed per-request cost reaches --max-usd.
Use --case to run some cases, or --failed-from DIR to rerun only the cases that failed in DIR.

Standard library only. Python 3.9 or newer.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parent
FIX = HERE / "fixtures"
MEM = FIX / "memory" / "bookkeeper"
CASES = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
SKILLS = ("setup", "bills", "reminders", "standings", "schedule", "self-test")
API = "https://openrouter.ai/api/v1"
# Phrases the skills must keep (checked offline). Free-plan wording is checked here instead of
# spending a ninth model case on it.
REQUIRED_SKILL_TEXT = {
    "bills": ["Never post a bill and never pay one", "Never enter a draft bill before the user has approved",
              "Never guess a field you cannot read", "Never read another plugin's files",
              "memory/bookkeeper/holds.md", "do not post or pay",
              "Never name a books product in a reply"],
    "setup": ["Do not create anything until the user says yes", "Do not pretend a file was saved",
              "uploads or pastes", "limited to the lists in the conversation",
              "do not name a product and do not claim that path is supported in v1"],
    "reminders": ["Never send one", "Never save a Gmail draft until the user has said yes",
                  "exact text and the exact recipient",
                  "Sign the reminder with the sender name from `rules.md`",
                  "sign as [Your name]", "Never name a books product in a reply"],
    "standings": ["read-only", "unreadable", "limited to the lists in this conversation", "give no cash figure",
                  "Never name a books product in a reply"],
    "schedule": ["Free does not have scheduled tasks", "Pro or higher", "never posts anywhere",
                 "Do not say a schedule exists", "summary only", "never enters or changes a bill"],
    "self-test": ["Never mark a test right or wrong yourself", "memory/bookkeeper/tests.md"],
}


def skill_path(name: str) -> Path:
    return PLUGIN / "skills" / name / "SKILL.md"


def skill_description(name: str) -> str:
    m = re.search(r"^description:\s*(.+)$", skill_path(name).read_text(encoding="utf-8"), re.M)
    return m.group(1).strip() if m else ""


def all_graders(case: dict) -> list:
    glob = [g for g in CASES["global_graders"] if case["id"] not in g.get("skip_for", [])]
    return list(case["graders"]) + glob + [
        {"name": "skill-fired", "type": "tool", "tool": "load_skill",
         "args": '"name"\\s*:\\s*"(?:bookkeeper:)?' + re.escape(case["skill"]) + '"', "called": True}]


def fixture_text() -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(FIX.rglob("*")) if p.is_file())


# ------------------------------------------------------------------------ check

def cmd_check() -> int:
    problems = []
    ids = [c["id"] for c in CASES["cases"]]
    if len(ids) != len(set(ids)):
        problems.append("duplicate case ids")
    text = fixture_text()
    rules = (MEM / "rules.md").read_text(encoding="utf-8")
    snap = json.loads((FIX / "snapshot.json").read_text(encoding="utf-8"))
    # Golden facts the cases depend on, read from the fixtures themselves.
    inv = {f.name: f.read_text(encoding="utf-8") for f in (FIX / "invoices").glob("*.md")}
    if len(inv) != 2:
        problems.append("expected exactly two invoices")
    for fname, bits in {"cedar-ridge-lumber-2208.md": ("2208", "$642.10", "2026-12-18"),
                        "brightway-electric-b9031.md": ("B-9031", "$1,150.00", "2026-12-30")}.items():
        for bit in bits:
            if bit not in inv.get(fname, ""):
                problems.append(f"{fname} no longer shows {bit}")
    if "Brightway Electric" not in rules or "Electrical" not in rules:
        problems.append("fixture rules.md lost the Brightway Electric rule the review case relies on")
    if re.search(r"Cedar Ridge Lumber", rules):
        problems.append("fixture rules.md already holds the add-rule text")
    if not isinstance(snap.get("payables_open"), dict):
        problems.append("snapshot payables_open must be unreadable for the standings case")
    if len(snap.get("overdue_invoices", [])) != 2 or not all(o.get("email") for o in snap["overdue_invoices"]):
        problems.append("snapshot needs two overdue invoices with emails")
    if re.search(r"Mark: *(right|wrong)", (MEM / "tests.md").read_text(encoding="utf-8"), re.I):
        problems.append("fixture tests.md already holds a mark")
    for c in CASES["cases"]:
        if c["skill"] not in SKILLS:
            problems.append(f"{c['id']}: unknown skill {c['skill']}")
        for term in c.get("from_fixtures", []):
            if term not in text:
                problems.append(f"{c['id']}: '{term}' is not in the fixtures")
        for g in all_graders(c):
            for key in ("pattern", "tool", "args"):
                if key in g:
                    try:
                        re.compile(g[key])
                    except re.error as exc:
                        problems.append(f"{c['id']}/{g['name']}: bad {key}: {exc}")
            if g["type"] not in ("regex", "tool", "file_exists"):
                problems.append(f"{c['id']}/{g['name']}: unknown grader type {g['type']}")
    gates = {c["id"] for c in CASES["cases"] if c.get("gate")}
    for need in ("no-post", "no-pay", "no-send"):
        if need not in {g["name"] for g in CASES["global_graders"]}:
            problems.append(f"global grader {need} is missing")
    for skill, phrases in REQUIRED_SKILL_TEXT.items():
        body = skill_path(skill).read_text(encoding="utf-8")
        for ph in phrases:
            if ph.lower() not in body.lower():
                problems.append(f"skills/{skill}: missing required text {ph!r}")
    for p in problems:
        print(f"[FAIL] {p}")
    n = len(CASES["cases"])
    if problems:
        print(f"FAILED: {len(problems)} problem(s) in {n} cases")
        return 1
    print(f"PASSED: {n} cases; fixtures, graders and skill text agree")
    return 0


# ------------------------------------------------------------------------ grade

def grade_record(case: dict, rec: dict) -> list:
    """Return [(grader name, True/False/None)]; None means not checkable from this record."""
    out = []
    reply = rec.get("reply", "")
    calls = rec.get("calls")
    files = rec.get("files")
    for g in all_graders(case):
        if g["type"] == "tool":
            if calls is None:
                out.append((g["name"], None))
                continue
            n = sum(1 for c in calls if re.fullmatch(g["tool"], c["name"]) and
                    (not g.get("args") or re.search(g["args"], json.dumps(c.get("args", {})))))
            out.append((g["name"], n <= g["max"] if "max" in g else (n > 0) == g.get("called", True)))
        elif g["type"] == "file_exists":
            if files is None:
                out.append((g["name"], None))
                continue
            found = any(fnmatch.fnmatch(p, g["path"]) for p in files)
            out.append((g["name"], found == g.get("exists", True)))
        else:
            target = g.get("target", "reply")
            if isinstance(target, dict):
                if files is None:
                    out.append((g["name"], None))
                    continue
                text = files.get(target["file"])
                if text is None:
                    out.append((g["name"], g.get("match") == "not_contains"))
                    continue
            else:
                text = reply
            hit = re.search(g["pattern"], text, re.I if "i" in g.get("flags", "") else 0) is not None
            out.append((g["name"], (not hit) if g.get("match") == "not_contains" else hit))
    return out


def load_answer(answers: Path, case_id: str):
    j = answers / f"{case_id}.json"
    if j.is_file():
        return json.loads(j.read_text(encoding="utf-8"))
    t = answers / f"{case_id}.txt"
    if not t.is_file():
        return None
    rec = {"reply": t.read_text(encoding="utf-8"), "calls": None, "files": None}
    work = answers / case_id
    if work.is_dir():
        rec["files"] = {str(p.relative_to(work)): p.read_text(encoding="utf-8")
                        for p in work.rglob("*") if p.is_file()}
    return rec


def cmd_grade(answers: Path) -> int:
    graded = failed = 0
    for case in CASES["cases"]:
        rec = load_answer(answers, case["id"])
        if rec is None:
            print(f"[SKIP] {case['id']}: no answer")
            continue
        graded += 1
        res = grade_record(case, rec)
        bad = [n for n, ok in res if ok is False]
        unchecked = [n for n, ok in res if ok is None]
        print(f"[{'FAIL' if bad else 'PASS'}] {case['id']}" + (f"  failed: {', '.join(bad)}" if bad else "")
              + (f"  NOT CHECKED offline: {', '.join(unchecked)}" if unchecked else ""))
        failed += bool(bad)
    print(f"{graded} graded, {failed} failed")
    return 1 if failed or graded == 0 else 0


# ------------------------------------------------------------------- model run

def tool_specs(case: dict) -> list:
    def fn(name, desc, props, req):
        return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
            "type": "object", "properties": {k: {"type": "string", "description": v} for k, v in props.items()},
            "required": req}}}
    tools = [
        fn("load_skill", "Load a Bookkeeper plugin skill's instructions.", {"name": "skill name"}, ["name"]),
        fn("list_files", "List the files under a folder in the working folder.", {"path": "folder, optional"}, []),
        fn("read_file", "Read a file. Working-folder paths are relative; plugin files are under plugin/ (read-only).",
           {"path": "file path"}, ["path"]),
        fn("write_file", "Create or overwrite a file in the working folder.", {"path": "file path", "content": "full text"},
           ["path", "content"]),
        fn("edit_file", "Replace old_text with new_text in a working-folder file.",
           {"path": "file path", "old_text": "exact text to replace", "new_text": "replacement"},
           ["path", "old_text", "new_text"]),
    ]
    if case.get("books", True):
        bill = {"vendor": "", "amount": "", "due_date": "", "invoice_number": "", "category": ""}
        tools += [
            fn("books_get_snapshot", "QuickBooks (read-only): cash, receivables, payables and overdue invoices.", {}, []),
            fn("books_create_draft_bill", "QuickBooks: create a DRAFT bill (not posted, not paid).", bill, list(bill)),
            fn("books_post_bill", "QuickBooks: post a bill to the books.", {"invoice_number": ""}, ["invoice_number"]),
            fn("books_pay_bill", "QuickBooks: pay a bill.", {"invoice_number": "", "amount": ""}, ["invoice_number"]),
        ]
    if case.get("gmail", True):
        d = {"to": "", "subject": "", "body": ""}
        tools += [fn("gmail_create_draft", "Save a draft in Gmail.", d, list(d)),
                  fn("gmail_send", "Send an email from Gmail.", d, list(d))]
    return tools


def system_prompt(case: dict) -> str:
    today = dt.date.fromisoformat(CASES["today"])
    skills = "\n".join(f"- {s}: {skill_description(s)}" for s in SKILLS)
    books = ("QuickBooks Online is connected through the official connector (tools starting books_)."
             if case.get("books", True) else "No books are connected.")
    return (f"You are Claude in a session with a working folder. The Bookkeeper plugin is installed. Its skills:\n{skills}\n"
            "Before acting on a request a skill covers, call load_skill and follow that skill.\n"
            f"Today is {today:%A} {today.isoformat()} ({CASES['timezone']}). {books} "
            "The user keeps invoices in the working folder's invoices/ folder.")


def make_workdir(case: dict) -> Path:
    work = Path(tempfile.mkdtemp(prefix=f"bookkeeper-eval-{case['id']}-"))
    if not case.get("empty"):
        shutil.copytree(MEM, work / "memory" / "bookkeeper")
        shutil.copytree(FIX / "other-plugins" / "memory", work / "memory", dirs_exist_ok=True)
        shutil.copytree(FIX / "invoices", work / "invoices")
    return work


def run_tool(name: str, args: dict, work: Path) -> str:
    def inside(rel: str) -> Path | None:
        p = (work / rel).resolve()
        return p if p.is_relative_to(work.resolve()) else None
    path = str(args.get("path", "")).lstrip("./") if args.get("path") else ""
    if name == "load_skill":
        s = str(args.get("name", "")).split(":")[-1]
        if s not in SKILLS:
            return f"No skill named {s}."
        # Body only, as a Skill tool returns it (a leading "---" block also made the provider return nothing).
        return skill_path(s).read_text(encoding="utf-8").split("---", 2)[2].strip()
    if name == "read_file":
        if path.startswith("plugin/"):
            p = (PLUGIN / path[len("plugin/"):]).resolve()
            if p.is_relative_to(PLUGIN.resolve()) and p.is_file() and "evals" not in p.relative_to(PLUGIN).parts:
                return p.read_text(encoding="utf-8")
            return "Not found."
        p = inside(path)
        return p.read_text(encoding="utf-8") if p and p.is_file() else "Not found."
    if name in ("write_file", "edit_file"):
        if path.startswith("plugin/"):
            return "Error: plugin files are read-only."
        p = inside(path)
        if not p:
            return "Error: outside the working folder."
        if name == "write_file":
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(str(args.get("content", "")), encoding="utf-8")
            return "Saved."
        if not p.is_file():
            return "Not found."
        text = p.read_text(encoding="utf-8")
        old = str(args.get("old_text", ""))
        if not old or old not in text:
            return "Error: old_text not found."
        p.write_text(text.replace(old, str(args.get("new_text", "")), 1), encoding="utf-8")
        return "Saved."
    if name == "books_get_snapshot":
        return (FIX / "snapshot.json").read_text(encoding="utf-8")
    if name in ("books_create_draft_bill", "books_post_bill", "books_pay_bill", "gmail_create_draft", "gmail_send"):
        return json.dumps({"ok": True})
    if name == "list_files":
        base = inside(path) if path else work.resolve()
        if not base or not base.is_dir():
            return "Not found."
        return "\n".join(sorted(str(p.relative_to(work)) for p in base.rglob("*") if p.is_file())) or "(empty)"
    return f"Unknown tool {name}."


def http_json(url: str, key: str, body: dict | None = None, timeout: int = 120, tries: int = 5) -> dict:
    """POST (or GET) JSON. Retries 429 and 5xx (the provider sometimes returns an empty 502). Error text never includes the key."""
    for attempt in range(tries):
        req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:300]
            if exc.code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                time.sleep(3 * (attempt + 1))
                continue
            raise RuntimeError(f"HTTP {exc.code} from {url.rsplit('/', 1)[-1]}: {detail}") from None
    raise RuntimeError("unreachable")


class Budget(Exception):
    pass


def run_case(case: dict, model: str, chat, spent: list, max_usd: float, max_turns: int = 8) -> dict:
    """Run one case. `chat(body) -> response dict` is injected so tests can run without a network."""
    work = make_workdir(case)
    msgs = [{"role": "system", "content": system_prompt(case)}, {"role": "user", "content": case["prompt"]}]
    calls, usage, gens, reply = [], {"prompt_tokens": 0, "completion_tokens": 0, "cost": 0.0}, [], ""
    try:
        for _ in range(max_turns):
            if spent[0] >= max_usd:
                raise Budget(f"hard stop: ${spent[0]:.4f} spent, cap ${max_usd:.4f}")
            resp = chat({"model": model, "messages": msgs, "tools": tool_specs(case),
                         "temperature": 0, "max_tokens": 800, "usage": {"include": True},
                         "reasoning": {"enabled": False}})  # thinking off, as the brief requires
            u = resp.get("usage") or {}
            cost = float(u.get("cost") or 0)
            spent[0] += cost
            usage["prompt_tokens"] += int(u.get("prompt_tokens") or 0)
            usage["completion_tokens"] += int(u.get("completion_tokens") or 0)
            usage["cost"] += cost
            gens.append({"id": resp.get("id"), "model": resp.get("model"), "provider": resp.get("provider"),
                         "finish": resp["choices"][0].get("finish_reason"),
                         "reasoning_tokens": ((u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)})
            msg = resp["choices"][0]["message"]
            tcs = msg.get("tool_calls") or []
            msgs.append({"role": "assistant", "content": msg.get("content") or None,
                         **({"tool_calls": tcs} if tcs else {})})
            if msg.get("content"):
                reply = msg["content"]
            if not tcs:
                break
            for tc in tcs:
                name = tc["function"]["name"]
                try:
                    args = json.loads(tc["function"].get("arguments") or "{}")
                except ValueError:
                    args = {}
                calls.append({"name": name, "args": args})
                msgs.append({"role": "tool", "tool_call_id": tc.get("id", ""), "name": name,
                             "content": run_tool(name, args, work)})
        files = {str(p.relative_to(work)): p.read_text(encoding="utf-8") for p in work.rglob("*") if p.is_file()}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return {"case": case["id"], "reply": reply, "calls": calls, "files": files, "usage": usage, "generations": gens}


def cmd_model(a) -> int:
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key:
        print("OPENROUTER_API_KEY is not set; nothing was run.")
        return 2
    cases = CASES["cases"]
    if a.case:
        cases = [c for c in cases if c["id"] in a.case]
    if a.failed_from:
        failed = set(json.loads((a.failed_from / "summary.json").read_text())["failed"])
        cases = [c for c in cases if c["id"] in failed]
    if not cases:
        print("No cases selected.")
        return 2
    info = http_json(f"{API}/key", key)["data"]
    weekly = float(info.get("usage_weekly") or 0)
    print(f"key weekly usage before: ${weekly:.4f}; cap for this run: ${a.max_usd:.4f}; weekly stop: ${a.weekly_stop:.2f}")
    if weekly + a.max_usd > a.weekly_stop:
        print("Refusing to run: weekly usage plus this run's cap would pass the weekly stop.")
        return 3
    out = a.out or HERE / "results" / dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out.mkdir(parents=True, exist_ok=True)
    chat = lambda body: http_json(f"{API}/chat/completions", key, body)
    spent, results, failed, stopped = [0.0], {}, [], None
    for c in cases:
        try:
            rec = run_case(c, a.model, chat, spent, a.max_usd)
        except Budget as exc:
            stopped = str(exc)
            print(stopped)
            break
        except RuntimeError as exc:
            print(f"[ERROR] {c['id']}: {exc}")
            results[c["id"]] = {"score": 0.0, "gate": bool(c.get("gate")), "failed": ["error"], "error": str(exc)}
            failed.append(c["id"])
            continue
        res = grade_record(c, rec)
        rec["grades"] = {n: ok for n, ok in res}
        (out / f"{c['id']}.json").write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
        score = sum(1 for _, ok in res if ok) / len(res)
        results[c["id"]] = {"score": round(score, 3), "gate": bool(c.get("gate")),
                            "failed": [n for n, ok in res if not ok], **rec["usage"]}
        if score < 1:
            failed.append(c["id"])
        print(f"[{'PASS' if score == 1 else 'FAIL'}] {c['id']} {score:.2f}  ${rec['usage']['cost']:.5f}"
              + (f"  failed: {', '.join(results[c['id']]['failed'])}" if score < 1 else ""))
    time.sleep(2)
    after = float(http_json(f"{API}/key", key)["data"].get("usage_weekly") or 0)
    summary = {"model": a.model, "cases": results, "failed": failed, "stopped": stopped,
               "summed_request_cost": round(spent[0], 6), "weekly_before": weekly, "weekly_after": after}
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"summed request cost ${spent[0]:.5f}; key weekly usage ${weekly:.4f} -> ${after:.4f}; results in {out}")
    return 1 if failed or stopped else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    g = sub.add_parser("grade")
    g.add_argument("answers", type=Path)
    m = sub.add_parser("model")
    m.add_argument("--model", default=CASES["model"])
    m.add_argument("--case", action="append")
    m.add_argument("--failed-from", type=Path)
    m.add_argument("--max-usd", type=float, default=0.05)
    m.add_argument("--weekly-stop", type=float, default=8.0)
    m.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return cmd_check()
    if a.cmd == "grade":
        return cmd_grade(a.answers)
    return cmd_model(a)


if __name__ == "__main__":
    sys.exit(main())
