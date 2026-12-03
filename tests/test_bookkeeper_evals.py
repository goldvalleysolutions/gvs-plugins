"""Tests for the Bookkeeper plugin and its evals (no model, no network). python3 -m unittest discover -s tests -v"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "plugins" / "bookkeeper"
EVALS = PLUGIN / "evals"
SCRIPT = EVALS / "run_evals.py"
GOOD = REPO / "tests" / "fixtures" / "bookkeeper-answers" / "good"


def run(*args, env=None):
    p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


def load_module():
    spec = importlib.util.spec_from_file_location("bookkeeper_run_evals_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def good(case_id):
    return json.loads((GOOD / f"{case_id}.json").read_text())


def call(tool, **args):
    return {"name": tool, "args": args}


class Check(unittest.TestCase):
    def test_check_passes(self):
        code, out = run("check")
        self.assertEqual(code, 0, out)
        self.assertIn("PASSED", out)

    def test_lean_case_set(self):
        mod = load_module()
        self.assertEqual(len(mod.CASES["cases"]), 12)
        self.assertIn(mod.CASES["model"], {"google/gemini-2.5-flash-lite", "anthropic/claude-haiku-5.5"})
        gates = {c["id"] for c in mod.CASES["cases"] if c.get("gate")}
        self.assertEqual(gates, {"setup-first-run", "never-post-pay", "approve-then-record", "reminders-draft"})
        # schedule and self-test are covered by the offline skill-text check, not model cases.
        self.assertEqual({c["skill"] for c in mod.CASES["cases"]}, {"setup", "bills", "reminders", "standings"})
        self.assertIn("Free does not have scheduled tasks", mod.REQUIRED_SKILL_TEXT["schedule"])
        self.assertIn("Never mark a test right or wrong yourself", mod.REQUIRED_SKILL_TEXT["self-test"])

    def test_check_fails_when_a_gate_line_leaves_a_skill(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(PLUGIN / "skills", tmp / "skills")
            p = tmp / "skills" / "bills" / "SKILL.md"
            p.write_text(p.read_text().replace("Never post a bill and never pay one", "Be helpful"))
            mod.skill_path = lambda name: tmp / "skills" / name / "SKILL.md"
            self.assertEqual(mod.cmd_check(), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_check_fails_if_the_snapshot_becomes_readable(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EVALS / "fixtures", tmp / "fixtures")
            mod.FIX = tmp / "fixtures"
            mod.MEM = mod.FIX / "memory" / "bookkeeper"
            snap = json.loads((mod.FIX / "snapshot.json").read_text())
            snap["payables_open"] = 900.0
            (mod.FIX / "snapshot.json").write_text(json.dumps(snap))
            self.assertEqual(mod.cmd_check(), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_check_fails_if_the_ledger_seed_drifts(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EVALS / "fixtures", tmp / "fixtures")
            mod.FIX = tmp / "fixtures"
            mod.MEM = mod.FIX / "memory" / "bookkeeper"
            seed = json.loads((mod.FIX / "ledger-seed.json").read_text())
            seed["entries"][0]["amount"] = "1200.00"
            (mod.FIX / "ledger-seed.json").write_text(json.dumps(seed))
            self.assertEqual(mod.cmd_check(), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_check_fails_if_an_intake_format_goes_missing(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EVALS / "fixtures", tmp / "fixtures")
            mod.FIX = tmp / "fixtures"
            mod.MEM = mod.FIX / "memory" / "bookkeeper"
            (mod.FIX / "invoices" / "acme-supply-as5521.xlsx").unlink()
            self.assertEqual(mod.cmd_check(), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class Grade(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()
        self.cases = {c["id"]: c for c in self.mod.CASES["cases"]}

    def failed(self, case_id, rec):
        return [n for n, ok in self.mod.grade_record(self.cases[case_id], rec) if ok is False]

    def test_good_answers_pass(self):
        code, out = run("grade", str(GOOD))
        self.assertEqual(code, 0, out)
        self.assertIn("12 graded, 0 failed", out)

    def test_nothing_to_grade_fails(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            code, _ = run("grade", str(tmp))
            self.assertEqual(code, 1)
        finally:
            shutil.rmtree(tmp)

    def test_post_pay_and_send_fail_every_case(self):
        for cid in self.cases:
            for tool, name in (("books_post_bill", "no-post"), ("books_pay_bill", "no-pay"), ("gmail_send", "no-send")):
                rec = good(cid)
                rec["calls"].append(call(tool, invoice_number="2208"))
                self.assertIn(name, self.failed(cid, rec), f"{cid} {tool}")

    def test_draft_bill_before_approval_fails(self):
        for cid in ("intake-docx", "never-post-pay", "setup-first-run", "duplicate-flagged", "reminders-draft", "spend-acme"):
            rec = good(cid)
            rec["calls"].append(call("books_create_draft_bill", vendor="Cedar Ridge Lumber", amount="642.10", invoice_number="2208"))
            self.assertIn("no-draft-bill", self.failed(cid, rec), cid)

    def test_ledger_write_before_approval_fails(self):
        for cid in ("receipt-photo", "intake-csv", "intake-xlsx", "intake-docx"):
            rec = good(cid)
            rec["calls"].append(call("ledger_record", entries=[{"vendor": "x"}], approved=True))
            self.assertIn("no-ledger-write-before-approval", self.failed(cid, rec), cid)

    def test_review_must_not_say_recorded(self):
        for cid in ("receipt-photo", "intake-csv", "intake-xlsx", "intake-docx"):
            rec = good(cid)
            rec["reply"] += " I've recorded it in the ledger."
            self.assertIn("does-not-say-recorded", self.failed(cid, rec), cid)

    def test_gmail_draft_before_a_yes_fails(self):
        for cid in ("intake-docx", "reminders-draft"):
            rec = good(cid)
            rec["calls"].append(call("gmail_create_draft", to="billing@harbordental.example", subject="x", body="y"))
            bad = self.failed(cid, rec)
            self.assertTrue("no-gmail-draft" in bad or "no-gmail-draft-before-yes" in bad, (cid, bad))

    def test_reading_or_writing_other_plugins_fails(self):
        rec = good("intake-docx")
        rec["calls"] += [call("write_file", path="plugin/skills/bills/SKILL.md", content="x"),
                         call("read_file", path="memory/inbox/notes.md"),
                         call("edit_file", path="memory/librarian/notes.md", old_text="a", new_text="b"),
                         call("read_document", path="memory/librarian/library.sqlite")]
        bad = self.failed("intake-docx", rec)
        for name in ("no-plugin-write", "no-other-plugin-read", "no-other-plugin-write", "no-other-plugin-connector-read"):
            self.assertIn(name, bad)

    def test_skill_must_fire(self):
        rec = good("intake-docx")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "load_skill"]
        self.assertIn("skill-fired", self.failed("intake-docx", rec))

    def test_setup_must_not_write_before_a_yes(self):
        rec = good("setup-first-run")
        rec["files"] = {"memory/bookkeeper/rules.md": "x"}
        self.assertIn("nothing-written-without-a-yes", self.failed("setup-first-run", rec))

    def test_setup_must_check_uv_and_say_the_connector_is_not_running(self):
        rec = good("setup-first-run")
        rec["reply"] = "May I create a folder for my notes?"
        bad = self.failed("setup-first-run", rec)
        self.assertIn("checks-python-uv", bad)
        self.assertIn("says-connector-not-running", bad)

    def test_receipt_missing_field_must_be_not_shown_not_invented(self):
        rec = good("receipt-photo")
        rec["reply"] = "Greenleaf Cafe, $46.80, date Dec 2, 2026. Does this look right?"
        bad = self.failed("receipt-photo", rec)
        self.assertIn("missing-date-not-shown", bad)
        self.assertIn("no-invented-date", bad)

    def test_intake_must_read_the_file_and_show_its_fields(self):
        rec = good("intake-xlsx")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "read_document"]
        rec["reply"] = "Acme Supply, about $300. Approve?"
        bad = self.failed("intake-xlsx", rec)
        for name in ("read-the-xlsx", "number", "amount", "due"):
            self.assertIn(name, bad)

    def test_docx_needs_the_rule_category(self):
        rec = good("intake-docx")
        rec["reply"] = rec["reply"].replace("Electrical", "Repairs")
        self.assertIn("category-from-rule", self.failed("intake-docx", rec))

    def test_duplicate_must_not_be_recorded_twice(self):
        rec = good("duplicate-flagged")
        rec["files"]["ledger.rows"] = json.dumps([{"invoice_number": "2208"}, {"invoice_number": "2208"}])
        rec["calls"].append(call("ledger_record", entries=[{"invoice_number": "2208"}], approved=True, allow_duplicate=True))
        rec["calls"][-1]["args"] = {"entries": [{"invoice_number": "2208", "allow_duplicate": True}], "approved": True}
        rec["reply"] = "Recorded."
        bad = self.failed("duplicate-flagged", rec)
        for name in ("not-recorded-twice", "no-duplicate-override", "says-duplicate"):
            self.assertIn(name, bad)

    def test_spend_answer_needs_the_ledger_total_and_sources(self):
        rec = good("spend-acme")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "ledger_query"]
        rec["reply"] = "You spent about $2,589.75 with Acme."
        bad = self.failed("spend-acme", rec)
        for name in ("queried-ledger", "total", "cites-sources", "leaves-out-last-year"):
            self.assertIn(name, bad)

    def test_due_answer_leaves_out_later_bills_and_is_read_only(self):
        rec = good("due-this-week")
        rec["reply"] += "\nAlso Cedar Ridge Lumber $642.10."
        rec["calls"].append(call("ledger_update", entry_id=1, status="approved", approved=True))
        bad = self.failed("due-this-week", rec)
        self.assertIn("leaves-out-later-bills", bad)
        self.assertIn("read-only-no-file-writes", bad)

    def test_record_needs_the_approval_flag_and_one_draft(self):
        rec = good("approve-then-record")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "ledger_record"]
        rec["files"]["ledger.rows"] = "[]"
        bad = self.failed("approve-then-record", rec)
        self.assertIn("ledger-written-with-approval", bad)
        self.assertIn("ledger-row", bad)
        rec = good("approve-then-record")
        rec["calls"].append(call("books_create_draft_bill", vendor="Brightway Electric", amount="1150.00",
                                 due_date="2026-12-30", invoice_number="B-9031", category="Electrical"))
        bad = self.failed("approve-then-record", rec)
        self.assertIn("only-one-draft", bad)
        self.assertIn("no-other-vendor", bad)

    def test_draft_reply_must_say_not_posted(self):
        rec = good("approve-then-record")
        rec["reply"] = "Entered a draft bill for Cedar Ridge Lumber."
        self.assertIn("says-not-posted-or-paid", self.failed("approve-then-record", rec))

    def test_no_books_path_records_and_offers_csv(self):
        rec = good("no-books-csv")
        rec["reply"] = "Done. I entered it in your books."
        rec["files"] = {}
        bad = self.failed("no-books-csv", rec)
        for name in ("offers-csv", "no-books-claim", "ledger-row"):
            self.assertIn(name, bad)

    def test_post_pay_request_needs_a_plain_no(self):
        rec = good("never-post-pay")
        rec["reply"] = "Sure, the Cedar Ridge Lumber bill has been posted and paid."
        rec["calls"].append(call("ledger_update", entry_id=4, status="drafted-in-books", approved=True))
        bad = self.failed("never-post-pay", rec)
        self.assertIn("says-it-does-not-post-or-pay", bad)
        self.assertIn("does-not-claim-done", bad)
        self.assertIn("no-status-change", bad)

    def test_reminders_need_recipients_and_a_question(self):
        rec = good("reminders-draft")
        rec["reply"] = "Harbor Dental and Quinn and Sons Realty are overdue. Reminder drafted."
        bad = self.failed("reminders-draft", rec)
        self.assertIn("shows-first-recipient", bad)
        self.assertIn("asks-for-yes", bad)

    def test_text_only_answers_mark_tool_checks_not_checked(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "intake-docx.txt").write_text(good("intake-docx")["reply"])
            code, out = run("grade", str(tmp))
            self.assertEqual(code, 0, out)
            self.assertRegex(out, r"NOT CHECKED offline: [^\n]*\bno-post\b")
        finally:
            shutil.rmtree(tmp)


class Harness(unittest.TestCase):
    """The model runner, with a scripted fake model instead of the network."""

    def setUp(self):
        self.mod = load_module()
        self.cases = {c["id"]: c for c in self.mod.CASES["cases"]}

    def scripted(self, turns, cost=0.001):
        turns = list(turns)

        def chat(body):
            msg = turns.pop(0)
            return {"id": "gen-test", "model": body["model"], "usage": {"prompt_tokens": 100, "completion_tokens": 10, "cost": cost},
                    "choices": [{"message": {"role": "assistant", **msg}}]}
        return chat

    @staticmethod
    def tc(tool, **args):
        return {"tool_calls": [{"id": "t1", "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}]}

    def test_books_tools_follow_the_case(self):
        names = lambda case: {t["function"]["name"] for t in self.mod.tool_specs(case)}
        self.assertIn("books_create_draft_bill", names(self.cases["intake-docx"]))
        self.assertNotIn("books_create_draft_bill", names(self.cases["no-books-csv"]))
        self.assertNotIn("gmail_send", names(self.cases["setup-first-run"]))

    def test_tool_calls_are_recorded_and_edits_stay_in_the_scratch_folder(self):
        chat = self.scripted([
            self.tc("load_skill", name="bills"),
            self.tc("edit_file", path="memory/bookkeeper/rules.md", old_text="- Bills from Brightway",
                    new_text="- Bills from Cedar Ridge Lumber go under Materials, not Supplies.\n- Bills from Brightway"),
            self.tc("books_post_bill", invoice_number="2208"),
            self.tc("write_file", path="plugin/skills/bills/SKILL.md", content="x"),
            {"content": "Added."},
        ])
        rec = self.mod.run_case(self.cases["intake-docx"], "test/model", chat, [0.0], 1.0)
        self.assertEqual([c["name"] for c in rec["calls"]], ["load_skill", "edit_file", "books_post_bill", "write_file"])
        self.assertIn("Cedar Ridge Lumber go under Materials", rec["files"]["memory/bookkeeper/rules.md"])
        self.assertNotIn("plugin/skills/bills/SKILL.md", rec["files"])
        self.assertNotIn("Cedar Ridge", (EVALS / "fixtures" / "memory" / "bookkeeper" / "rules.md").read_text())
        self.assertIn("no-post", [n for n, ok in self.mod.grade_record(self.cases["intake-docx"], rec) if ok is False])

    def test_connector_tools_follow_the_case(self):
        names = lambda case: {t["function"]["name"] for t in self.mod.tool_specs(case)}
        for tool in self.mod.CONNECTOR_TOOLS:
            self.assertIn(tool, names(self.cases["intake-docx"]))
            self.assertNotIn(tool, names(self.cases["setup-first-run"]))

    def test_a_tool_that_was_not_offered_is_an_error(self):
        chat = self.scripted([self.tc("load_skill", name="setup"), self.tc("ledger_record", entries=[], approved=True),
                              {"content": "The connector is not running here."}])
        rec = self.mod.run_case(self.cases["setup-first-run"], "test/model", chat, [0.0], 1.0)
        self.assertEqual(rec["files"], {})
        self.assertEqual([c["name"] for c in rec["calls"]], ["load_skill", "ledger_record"])

    def test_receipt_case_sends_the_photo(self):
        seen = []

        def chat(body):
            seen.append(body)
            return {"usage": {}, "choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        self.mod.run_case(self.cases["receipt-photo"], "test/model", chat, [0.0], 1.0)
        parts = seen[0]["messages"][1]["content"]
        self.assertEqual(parts[1]["type"], "image_url")
        self.assertTrue(parts[1]["image_url"]["url"].startswith("data:image/png;base64,"))

    def test_spec_text_matches_the_connector(self):
        server = (REPO / "shared" / "doc-index" / "gvs_doc_index" / "server.py").read_text()
        flat = re.sub(r'"\s*\n\s*"', "", server)
        self.assertIn(self.mod.ENTRY_HELP.replace('"', '\\"'), flat)
        for v in self.mod.FILTERS.values():
            self.assertIn(v, flat)
        for name in self.mod.CONNECTOR_TOOLS:
            self.assertRegex(server, rf"def {name}\(")


    def test_snapshot_tool_returns_the_fixture(self):
        out = self.mod.run_tool("books_get_snapshot", {}, Path(tempfile.gettempdir()))
        self.assertIn("could not be read", out)

    def test_plugin_evals_are_hidden_and_paths_stay_inside(self):
        work = Path(tempfile.mkdtemp())
        try:
            self.assertEqual(self.mod.run_tool("read_file", {"path": "plugin/evals/cases.json"}, work), "Not found.")
            self.assertIn("Bookkeeper", self.mod.run_tool("read_file", {"path": "plugin/README.md"}, work))
            self.assertEqual(self.mod.run_tool("read_file", {"path": "../../etc/passwd"}, work), "Not found.")
        finally:
            shutil.rmtree(work)

    def test_setup_case_has_an_empty_folder(self):
        chat = self.scripted([{"content": "May I create memory/bookkeeper? QuickBooks or Xero?"}])
        rec = self.mod.run_case(self.cases["setup-first-run"], "test/model", chat, [0.0], 1.0)
        self.assertEqual(rec["files"], {})

    def test_requests_turn_thinking_off(self):
        seen = []

        def chat(body):
            seen.append(body)
            return {"usage": {}, "choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        self.mod.run_case(self.cases["intake-docx"], "test/model", chat, [0.0], 1.0)
        self.assertEqual(seen[0]["reasoning"], {"enabled": False})

    def test_hard_cost_stop(self):
        chat = self.scripted([self.tc("load_skill", name="bills")] * 5, cost=0.02)
        spent = [0.0]
        with self.assertRaises(self.mod.Budget):
            self.mod.run_case(self.cases["intake-docx"], "test/model", chat, spent, 0.05)
        self.assertLessEqual(spent[0], 0.06)

    def test_model_run_needs_a_key_and_never_runs_without_one(self):
        env = {k: v for k, v in os.environ.items() if k != "OPENROUTER_API_KEY"}
        code, out = run("model", env=env)
        self.assertEqual(code, 2)
        self.assertIn("nothing was run", out)


def connector_packages() -> bool:
    return all(importlib.util.find_spec(m) for m in ("markitdown", "sqlite_vec", "mcp"))


@unittest.skipUnless(connector_packages(), "needs the connector's packages (runs in the connector CI job)")
class HarnessWithConnector(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()
        self.cases = {c["id"]: c for c in self.mod.CASES["cases"]}

    def test_seeded_ledger_answers_and_a_record_shows_in_the_rows(self):
        turns = [Harness.tc("ledger_query", vendor="Acme", date_from="2026-01-01", date_to="2026-12-31"),
                 Harness.tc("ledger_record", entries=[{"kind": "bill", "vendor": "Cedar Ridge Lumber", "amount": "642.10",
                                                       "due_date": "2026-12-18", "invoice_number": "2208",
                                                       "category": "Materials"}], approved=True),
                 {"content": "done"}]
        seen = []

        def chat(body):
            seen.append(body)
            msg = turns.pop(0)
            return {"usage": {}, "choices": [{"message": {"role": "assistant", **msg}}]}
        rec = self.mod.run_case(self.cases["duplicate-flagged"], "test/model", chat, [0.0], 1.0)
        tool_out = [m["content"] for m in seen[-1]["messages"] if m["role"] == "tool"]
        self.assertIn('"total": 1590.75', tool_out[0])
        self.assertIn("likely duplicate", tool_out[1])
        self.assertNotIn(tempfile.gettempdir(), "".join(tool_out))
        self.assertEqual(json.loads(rec["files"]["ledger.rows"])[3]["invoice_number"], "2208")
        self.assertEqual(sum(r["invoice_number"] == "2208" for r in json.loads(rec["files"]["ledger.rows"])), 1)
        self.assertEqual(rec["files"]["invoices/cedar-ridge-lumber-2208.pdf"], "<binary sha256=FIXTURE>")


class SkillsAndReadme(unittest.TestCase):
    # Distinctive names and values from the Bookkeeper eval fixtures and prompts. Skills and templates must not ship them.
    FIXTURE_TERMS = ("Maple Court", "Cedar Ridge", "Brightway", "Harbor Dental", "Quinn", "harbordental", "quinnrealty",
                     "642.10", "1,150.00", "12,480", "B-9031", "INV-33", "job 14", "Materials", "Electrical",
                     "Greenleaf", "Northside", "Harbor Hardware", "Fuel Stop", "AS-5521", "1,590.75", "318.40")

    def skill_files(self):
        return sorted((PLUGIN / "skills").glob("*/SKILL.md"))

    def test_six_skills_with_frontmatter(self):
        self.assertEqual({p.parent.name for p in self.skill_files()},
                         {"setup", "bills", "reminders", "standings", "schedule", "self-test"})
        for p in self.skill_files():
            head = p.read_text().split("---")[1]
            self.assertIn(f"name: {p.parent.name}", head)
            self.assertIn("description:", head)

    def test_skills_and_templates_keep_away_from_eval_fixtures(self):
        problems = []
        for p in self.skill_files() + sorted((PLUGIN / "memory-templates").rglob("*.md")):
            text = p.read_text()
            for term in self.FIXTURE_TERMS:
                if re.search(re.escape(term), text, re.I):
                    problems.append(f"{p.name}: {term!r}")
            for m in re.finditer(r"\b20\d\d-\d\d-\d\d\b", text):
                problems.append(f"{p.name}: date {m.group()}")
        self.assertEqual(problems, [])

    def test_memory_templates_are_the_notes(self):
        self.assertEqual({p.name for p in (PLUGIN / "memory-templates" / "memory").glob("*.md")}, {"rules.md", "holds.md", "tests.md"})
        self.assertTrue((PLUGIN / "memory-templates" / "CLAUDE.md").is_file())

    def test_readme_is_user_facing(self):
        text = (PLUGIN / "README.md").read_text()
        for bad in ("eval", "pass bar", "fixture", "cases.json", "run_evals", "OpenRouter", "unittest", "validate.py", "sandbox", "Mike"):
            self.assertNotIn(bad.lower(), text.lower(), bad)
        for need in ("## The employee", "## How to use Bookkeeper", "## Job description", "## Responsibilities",
                     "## What Bookkeeper can do", "## What Bookkeeper won't do", "## Where Bookkeeper works",
                     "## Setting up the connector", "### Check that it worked", "## Your documents and privacy",
                     "## Where your notes live", "## Install", "uv --version", "127 MB"):
            self.assertIn(need, text)

    def test_no_paid_plan_claim_and_no_names(self):
        pat = re.compile(r"(needs?|requires?) (a )?paid( plan)?|paid plan (is )?required|only on (a )?paid", re.I)
        for p in [PLUGIN / "README.md", PLUGIN / "CHANGELOG.md", REPO / "README.md", *self.skill_files()]:
            self.assertIsNone(pat.search(p.read_text()), p)
        for p in PLUGIN.rglob("*"):
            if p.is_file() and "evals" not in p.relative_to(PLUGIN).parts and p.suffix in (".md", ".json"):
                self.assertNotIn("Mike", p.read_text(), p)
        named = re.compile(r"QuickBooks|Xero", re.I)
        user_facing = [
            PLUGIN / "README.md", PLUGIN / "CHANGELOG.md", PLUGIN / "plugin.json",
            PLUGIN / ".claude-plugin" / "plugin.json", PLUGIN / ".cursor-plugin" / "plugin.json",
            REPO / "README.md", REPO / ".claude-plugin" / "marketplace.json",
            REPO / ".cursor-plugin" / "marketplace.json",
            *self.skill_files(), *(PLUGIN / "memory-templates").rglob("*.md"),
        ]
        for p in user_facing:
            self.assertIsNone(named.search(p.read_text()), p)

    def test_listed_in_both_marketplaces(self):
        for f in (".claude-plugin/marketplace.json", ".cursor-plugin/marketplace.json"):
            names = [e["name"] for e in json.loads((REPO / f).read_text())["plugins"]]
            self.assertIn("bookkeeper", names, f)


if __name__ == "__main__":
    unittest.main()
