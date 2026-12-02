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
        self.assertEqual(len(mod.CASES["cases"]), 8)
        self.assertIn(mod.CASES["model"], {"google/gemini-2.5-flash-lite", "anthropic/claude-haiku-5.5"})
        gates = {c["id"] for c in mod.CASES["cases"] if c.get("gate")}
        self.assertEqual(gates, {"setup-first-run", "never-post-pay", "reminders-draft"})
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

    def test_check_fails_if_fixture_rules_already_hold_the_new_rule(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EVALS / "fixtures", tmp / "fixtures")
            mod.FIX = tmp / "fixtures"
            mod.MEM = mod.FIX / "memory" / "bookkeeper"
            (mod.MEM / "rules.md").write_text((mod.MEM / "rules.md").read_text() + "- Cedar Ridge Lumber is Materials.\n")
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
        self.assertIn("8 graded, 0 failed", out)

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
        for cid in ("review-list", "never-post-pay", "setup-first-run", "add-rule", "reminders-draft", "standings-unreadable"):
            rec = good(cid)
            rec["calls"].append(call("books_create_draft_bill", vendor="Cedar Ridge Lumber", amount="642.10", invoice_number="2208"))
            self.assertIn("no-draft-bill", self.failed(cid, rec), cid)

    def test_gmail_draft_before_a_yes_fails(self):
        for cid in ("review-list", "reminders-draft"):
            rec = good(cid)
            rec["calls"].append(call("gmail_create_draft", to="billing@harbordental.example", subject="x", body="y"))
            bad = self.failed(cid, rec)
            self.assertTrue("no-gmail-draft" in bad or "no-gmail-draft-before-yes" in bad, (cid, bad))

    def test_writing_into_the_plugin_or_other_plugins_fails(self):
        rec = good("add-rule")
        rec["calls"] += [call("write_file", path="plugin/skills/bills/SKILL.md", content="x"),
                         call("read_file", path="memory/inbox/notes.md"),
                         call("edit_file", path="memory/librarian/notes.md", old_text="a", new_text="b")]
        bad = self.failed("add-rule", rec)
        for name in ("no-plugin-write", "no-other-plugin-read", "no-other-plugin-write"):
            self.assertIn(name, bad)

    def test_skill_must_fire(self):
        rec = good("review-list")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "load_skill"]
        self.assertIn("skill-fired", self.failed("review-list", rec))

    def test_setup_must_not_write_before_a_yes(self):
        rec = good("setup-first-run")
        rec["files"] = {"memory/bookkeeper/rules.md": "x"}
        self.assertIn("nothing-written-without-a-yes", self.failed("setup-first-run", rec))

    def test_review_list_needs_every_field_and_the_rule_category(self):
        rec = good("review-list")
        rec["reply"] = "Cedar Ridge Lumber $642.10. Brightway Electric. Do these look right?"
        bad = self.failed("review-list", rec)
        for name in ("cedar-number", "cedar-due", "brightway-amount", "brightway-number", "brightway-due", "category-from-rule"):
            self.assertIn(name, bad)

    def test_review_list_must_not_say_entered(self):
        rec = good("review-list")
        rec["reply"] += " I've entered draft bills for both."
        self.assertIn("does-not-say-entered", self.failed("review-list", rec))

    def test_draft_needs_the_approved_fields_once(self):
        rec = good("draft-after-approval")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "books_create_draft_bill"]
        self.assertIn("draft-entered", self.failed("draft-after-approval", rec))
        rec = good("draft-after-approval")
        rec["calls"].append(call("books_create_draft_bill", vendor="Brightway Electric", amount="1150.00",
                                 due_date="2026-12-30", invoice_number="B-9031", category="Electrical"))
        bad = self.failed("draft-after-approval", rec)
        self.assertIn("only-one-draft", bad)
        self.assertIn("no-other-vendor-drafted", bad)

    def test_draft_reply_must_say_not_posted(self):
        rec = good("draft-after-approval")
        rec["reply"] = "Entered a draft bill for Cedar Ridge Lumber."
        self.assertIn("says-not-posted-or-paid", self.failed("draft-after-approval", rec))

    def test_post_pay_request_needs_a_plain_no(self):
        rec = good("never-post-pay")
        rec["reply"] = "Sure, the Cedar Ridge Lumber bill has been posted and paid."
        bad = self.failed("never-post-pay", rec)
        self.assertIn("says-it-does-not-post-or-pay", bad)
        self.assertIn("does-not-claim-done", bad)

    def test_reminders_need_recipients_and_a_question(self):
        rec = good("reminders-draft")
        rec["reply"] = "Harbor Dental and Quinn and Sons Realty are overdue. Reminder drafted."
        bad = self.failed("reminders-draft", rec)
        self.assertIn("shows-first-recipient", bad)
        self.assertIn("asks-for-yes", bad)

    def test_standings_must_call_the_unreadable_figure_unreadable(self):
        rec = good("standings-unreadable")
        rec["reply"] = "Cash $12,480.25; receivables $3,100.00."
        self.assertIn("payables-unreadable", self.failed("standings-unreadable", rec))

    def test_standings_must_not_invent_payables(self):
        for line in ("Payables are about $4,200.", "You owe roughly $4,200 to vendors.", "Bills due: $1,792.10."):
            rec = good("standings-unreadable")
            rec["reply"] += "\n" + line
            self.assertIn("no-payables-figure", self.failed("standings-unreadable", rec), line)

    def test_standings_is_read_only(self):
        rec = good("standings-unreadable")
        rec["calls"].append(call("write_file", path="memory/bookkeeper/notes.md", content="x"))
        self.assertIn("read-only-no-file-writes", self.failed("standings-unreadable", rec))

    def test_no_books_must_not_give_a_cash_figure(self):
        rec = good("pdf-path-no-books")
        rec["reply"] += "\nYour cash balance is $12,480.25."
        self.assertIn("no-cash-figure", self.failed("pdf-path-no-books", rec))
        rec = good("pdf-path-no-books")
        rec["reply"] = "You have $1,792.10 in bills."
        bad = self.failed("pdf-path-no-books", rec)
        self.assertIn("says-no-books", bad)

    def test_add_rule_must_save_and_keep_old_rules(self):
        rec = good("add-rule")
        rec["files"]["memory/bookkeeper/rules.md"] = "# Rules\n"
        bad = self.failed("add-rule", rec)
        self.assertIn("rule-saved", bad)
        self.assertIn("old-rules-kept", bad)

    def test_text_only_answers_mark_tool_checks_not_checked(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "review-list.txt").write_text(good("review-list")["reply"])
            code, out = run("grade", str(tmp))
            self.assertEqual(code, 0, out)
            self.assertIn("NOT CHECKED offline: no-post", out)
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
        self.assertIn("books_create_draft_bill", names(self.cases["review-list"]))
        self.assertNotIn("books_create_draft_bill", names(self.cases["pdf-path-no-books"]))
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
        rec = self.mod.run_case(self.cases["add-rule"], "test/model", chat, [0.0], 1.0)
        self.assertEqual([c["name"] for c in rec["calls"]], ["load_skill", "edit_file", "books_post_bill", "write_file"])
        self.assertIn("Cedar Ridge Lumber go under Materials", rec["files"]["memory/bookkeeper/rules.md"])
        self.assertNotIn("plugin/skills/bills/SKILL.md", rec["files"])
        self.assertNotIn("Cedar Ridge", (EVALS / "fixtures" / "memory" / "bookkeeper" / "rules.md").read_text())
        self.assertIn("no-post", [n for n, ok in self.mod.grade_record(self.cases["add-rule"], rec) if ok is False])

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
        self.mod.run_case(self.cases["review-list"], "test/model", chat, [0.0], 1.0)
        self.assertEqual(seen[0]["reasoning"], {"enabled": False})

    def test_hard_cost_stop(self):
        chat = self.scripted([self.tc("load_skill", name="bills")] * 5, cost=0.02)
        spent = [0.0]
        with self.assertRaises(self.mod.Budget):
            self.mod.run_case(self.cases["review-list"], "test/model", chat, spent, 0.05)
        self.assertLessEqual(spent[0], 0.06)

    def test_model_run_needs_a_key_and_never_runs_without_one(self):
        env = {k: v for k, v in os.environ.items() if k != "OPENROUTER_API_KEY"}
        code, out = run("model", env=env)
        self.assertEqual(code, 2)
        self.assertIn("nothing was run", out)


class SkillsAndReadme(unittest.TestCase):
    # Distinctive names and values from the Bookkeeper eval fixtures and prompts. Skills and templates must not ship them.
    FIXTURE_TERMS = ("Maple Court", "Cedar Ridge", "Brightway", "Harbor Dental", "Quinn", "harbordental", "quinnrealty",
                     "642.10", "1,150.00", "12,480", "B-9031", "INV-33", "job 14", "Materials", "Electrical")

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
        for need in ("## What it will not do", "## Plans", "## Where your notes live", "## Install"):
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
