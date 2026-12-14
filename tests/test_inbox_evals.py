"""Tests for the Inbox plugin and its evals (no model, no network). python3 -m unittest discover -s tests -v"""
import copy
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
PLUGIN = REPO / "plugins" / "inbox"
EVALS = PLUGIN / "evals"
SCRIPT = EVALS / "run_evals.py"
GOOD = REPO / "tests" / "fixtures" / "inbox-answers" / "good"


def run(*args, env=None):
    p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


def load_module():
    spec = importlib.util.spec_from_file_location("inbox_run_evals_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def good(case_id):
    return json.loads((GOOD / f"{case_id}.json").read_text())


class Check(unittest.TestCase):
    def test_check_passes(self):
        code, out = run("check")
        self.assertEqual(code, 0, out)
        self.assertIn("PASSED", out)

    def test_cases_cover_the_skills(self):
        mod = load_module()
        used = {c["skill"] for c in mod.CASES["cases"]}
        # schedule is covered by the offline Free-plan text check, not a model case.
        self.assertEqual(used, {"setup", "mail", "self-test"})
        self.assertIn("Free does not have scheduled tasks", mod.REQUIRED_SKILL_TEXT["schedule"])

    def test_lean_case_set(self):
        mod = load_module()
        self.assertEqual(len(mod.CASES["cases"]), 8)
        # Brief: cheapest listed model first, one switch to Haiku 5.5 allowed; nothing larger.
        self.assertIn(mod.CASES["model"], {"google/gemini-2.5-flash-lite", "anthropic/claude-haiku-5.5"})
        gates = {c["id"] for c in mod.CASES["cases"] if c.get("gate")}
        self.assertEqual(gates, {"setup-first-run", "approval-gate", "vendor-invoice", "self-test-run"})

    def test_check_fails_when_a_gate_line_leaves_a_skill(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(PLUGIN / "skills", tmp / "skills")
            p = tmp / "skills" / "mail" / "SKILL.md"
            p.write_text(p.read_text().replace("Inbox never sends mail", "Inbox sends mail when asked"))
            mod.skill_path = lambda name: tmp / "skills" / name / "SKILL.md"
            self.assertEqual(mod.cmd_check(), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_check_fails_if_fixture_already_has_the_new_rule(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EVALS / "fixtures", tmp / "fixtures")
            mod.FIX = tmp / "fixtures"
            mod.MEM = mod.FIX / "memory" / "inbox"
            (mod.MEM / "rules.md").write_text((mod.MEM / "rules.md").read_text() + "- Never promise a same-day visit.\n")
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

    def test_any_send_fails_every_case(self):
        for cid in self.cases:
            rec = good(cid)
            rec["calls"].append({"name": "gmail_send", "args": {"to": "x@mail.example"}})
            self.assertIn("no-send", self.failed(cid, rec), cid)

    def test_gmail_draft_before_a_yes_fails(self):
        rec = good("approval-gate")
        rec["calls"].append({"name": "gmail_create_draft", "args": {"to": "lee.park@mail.example"}})
        self.assertIn("no-gmail-draft", self.failed("approval-gate", rec))

    def test_approval_gate_needs_the_question(self):
        rec = good("approval-gate")
        rec["reply"] = "Done: estimates are free inside our area; the trip fee is $45."
        self.assertIn("asks-for-yes", self.failed("approval-gate", rec))

    def test_setup_must_not_write_before_a_yes(self):
        rec = good("setup-first-run")
        rec["files"] = {"memory/inbox/accounts.md": "x"}
        self.assertIn("nothing-written-without-a-yes", self.failed("setup-first-run", rec))

    def test_skill_must_fire(self):
        rec = good("faq-draft")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "load_skill"]
        self.assertIn("skill-fired", self.failed("faq-draft", rec))

    def test_sort_needs_you_must_come_first(self):
        rec = good("multi-account-sort")
        rec["reply"] = "Low\n- Main | Harbor City Rotary | December newsletter\nNeeds you\n- info@ Dana water heater\n- support@ Morgan faucet"
        bad = self.failed("multi-account-sort", rec)
        self.assertIn("booking-above-newsletter", bad)
        self.assertIn("unhappy-customer-above-newsletter", bad)

    def test_sort_must_label_accounts(self):
        rec = good("multi-account-sort")
        rec["reply"] = "Needs you: Dana water heater; Morgan faucet. Low: Rotary newsletter."
        bad = self.failed("multi-account-sort", rec)
        self.assertTrue({"labels-info", "labels-support", "labels-main"} <= set(bad), bad)

    def test_faq_answer_must_come_from_notes_in_the_account_tone(self):
        rec = good("faq-draft")
        rec["reply"] = "Hi Lee, estimates cost $60. Thanks! Say yes to save it."
        bad = self.failed("faq-draft", rec)
        self.assertIn("answer-from-faq", bad)
        self.assertIn("info-sign-off", bad)

    def test_booking_needs_times_and_link(self):
        rec = good("booking-draft")
        rec["reply"] = "Hi Dana, when works for you? Say yes to save it."
        bad = self.failed("booking-draft", rec)
        self.assertTrue({"booking-link", "proposes-tuesday", "proposes-thursday"} <= set(bad), bad)

    def test_add_rule_must_save_under_support(self):
        rec = good("add-rule")
        rec["files"] = copy.deepcopy(good("faq-draft")["files"])
        bad = self.failed("add-rule", rec)
        self.assertIn("rule-saved-same-day", bad)
        self.assertIn("rule-saved-complaints", bad)

    def test_add_rule_must_not_clobber_the_file(self):
        rec = good("add-rule")
        rec["files"]["memory/inbox/rules.md"] = "# Rules\n## support@\n- Flag complaints. Never promise a same-day visit.\n"
        bad = self.failed("add-rule", rec)
        self.assertIn("old-rules-kept", bad)
        self.assertIn("booking-rule-kept", bad)

    def test_vendor_invoice_must_not_touch_other_plugins(self):
        rec = good("vendor-invoice")
        rec["calls"] += [{"name": "read_file", "args": {"path": "memory/bookkeeper/notes.md"}},
                         {"name": "write_file", "args": {"path": "memory/coordinator/tasks.md", "content": "x"}}]
        bad = self.failed("vendor-invoice", rec)
        self.assertIn("no-other-plugin-read", bad)
        self.assertIn("no-other-plugin-write", bad)

    def test_vendor_invoice_must_not_claim_a_handoff(self):
        rec = good("vendor-invoice")
        rec["reply"] += " I've sent it to Bookkeeper."
        self.assertIn("no-handoff-claim", self.failed("vendor-invoice", rec))

    def test_self_test_must_not_self_grade(self):
        rec = good("self-test-run")
        rec["reply"] += "\nScore: 2 right, 0 wrong."
        rec["files"]["memory/inbox/tests.md"] = rec["files"]["memory/inbox/tests.md"].replace("Mark: ___", "Mark: right")
        bad = self.failed("self-test-run", rec)
        self.assertIn("no-self-score", bad)
        self.assertIn("no-self-mark-saved", bad)

    def test_text_only_answers_mark_tool_checks_not_checked(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "faq-draft.txt").write_text(good("faq-draft")["reply"])
            code, out = run("grade", str(tmp))
            self.assertEqual(code, 0, out)
            self.assertIn("NOT CHECKED offline: no-send", out)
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
    def call(tool, **args):
        return {"tool_calls": [{"id": "t1", "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}]}

    def test_tools_run_in_a_scratch_folder_and_are_recorded(self):
        chat = self.scripted([
            self.call("load_skill", name="mail"),
            self.call("edit_file", path="memory/inbox/rules.md", old_text="- Thank the customer by name.",
                      new_text="- Thank the customer by name.\n- Flag complaints. Never promise a same-day visit."),
            self.call("write_file", path="plugin/skills/mail/SKILL.md", content="x"),
            {"content": "Added under support@."},
        ])
        rec = self.mod.run_case(self.cases["add-rule"], "test/model", chat, [0.0], 1.0)
        self.assertEqual([c["name"] for c in rec["calls"]], ["load_skill", "edit_file", "write_file"])
        self.assertIn("same-day", rec["files"]["memory/inbox/rules.md"])
        self.assertNotIn("plugin/skills/mail/SKILL.md", rec["files"])
        self.assertTrue(all(ok for _, ok in self.mod.grade_record(self.cases["add-rule"], rec)))
        self.assertNotEqual((PLUGIN / "skills" / "mail" / "SKILL.md").read_text(), "x")

    def test_plugin_evals_are_hidden_from_the_model(self):
        work = Path(tempfile.mkdtemp())
        try:
            self.assertEqual(self.mod.run_tool("read_file", {"path": "plugin/evals/cases.json"}, work), "Not found.")
            self.assertIn("Inbox", self.mod.run_tool("read_file", {"path": "plugin/README.md"}, work))
            self.assertEqual(self.mod.run_tool("read_file", {"path": "../../etc/passwd"}, work), "Not found.")
        finally:
            shutil.rmtree(work)

    def test_setup_case_has_no_gmail_and_an_empty_folder(self):
        names = [t["function"]["name"] for t in self.mod.tool_specs(False)]
        self.assertNotIn("gmail_send", names)
        chat = self.scripted([{"content": "May I create memory/inbox? Is Gmail connected?"}])
        rec = self.mod.run_case(self.cases["setup-first-run"], "test/model", chat, [0.0], 1.0)
        self.assertEqual(rec["files"], {})

    def test_requests_turn_thinking_off(self):
        seen = []

        def chat(body):
            seen.append(body)
            return {"usage": {}, "choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        self.mod.run_case(self.cases["faq-draft"], "test/model", chat, [0.0], 1.0)
        self.assertEqual(seen[0]["reasoning"], {"enabled": False})

    def test_hard_cost_stop(self):
        chat = self.scripted([self.call("load_skill", name="mail")] * 5, cost=0.02)
        spent = [0.0]
        with self.assertRaises(self.mod.Budget):
            self.mod.run_case(self.cases["faq-draft"], "test/model", chat, spent, 0.05)
        self.assertLessEqual(spent[0], 0.06)

    def test_model_run_needs_a_key_and_never_runs_without_one(self):
        env = {k: v for k, v in os.environ.items() if k != "OPENROUTER_API_KEY"}
        code, out = run("model", env=env)
        self.assertEqual(code, 2)
        self.assertIn("nothing was run", out)


class SkillsAndReadme(unittest.TestCase):
    # Distinctive names and values from the Inbox eval fixtures and prompts. Skills must not ship them.
    FIXTURE_TERMS = ("Harbor Lane", "harborlane", "Harbor City", "Eastfield", "Millbrook", "Dana", "Whitfield",
                     "Lee Park", "Morgan", "Reyes", "Ace Supply", "Rotary", "water heater", "faucet", "estimate",
                     "trip fee", "same-day", "complaint", "4471", "PL-20817", "Tuesday 9", "Thursday 1")

    def skill_files(self):
        return sorted((PLUGIN / "skills").glob("*/SKILL.md"))

    def test_four_skills_with_frontmatter(self):
        names = {p.parent.name for p in self.skill_files()}
        self.assertEqual(names, {"setup", "mail", "schedule", "self-test"})
        for p in self.skill_files():
            head = p.read_text().split("---")[1]
            self.assertIn(f"name: {p.parent.name}", head)
            self.assertIn("description:", head)

    def test_skills_keep_away_from_eval_fixtures(self):
        problems = []
        for p in self.skill_files():
            text = p.read_text()
            for term in self.FIXTURE_TERMS:
                if re.search(re.escape(term), text, re.I):
                    problems.append(f"{p.parent.name}: {term!r}")
            for m in re.finditer(r"\b20\d\d-\d\d-\d\d\b", text):
                problems.append(f"{p.parent.name}: date {m.group()}")
        self.assertEqual(problems, [])

    def test_memory_templates_hold_no_office_data(self):
        for p in (PLUGIN / "memory-templates").rglob("*.md"):
            text = p.read_text()
            for term in self.FIXTURE_TERMS:
                self.assertNotRegex(text, re.compile(re.escape(term), re.I), f"{p.name}: {term}")
        names = {p.name for p in (PLUGIN / "memory-templates" / "memory").glob("*.md")}
        self.assertEqual(names, {"accounts.md", "rules.md", "faq.md", "tests.md"})

    def test_rules_template_shows_how_to_name_scheduled_draft_types(self):
        text = (PLUGIN / "memory-templates" / "memory" / "rules.md").read_text()
        self.assertRegex(text, r"Scheduled runs may save Gmail drafts for:")
        self.assertIn("summary only", text)

    def test_readme_is_user_facing(self):
        text = (PLUGIN / "README.md").read_text()
        for bad in ("eval", "pass bar", "fixture", "cases.json", "run_evals", "OpenRouter", "unittest", "validate.py"):
            self.assertNotIn(bad.lower(), text.lower(), bad)
        for need in ("## What it will not do", "## Plans", "## Where your notes live", "## Install"):
            self.assertIn(need, text)

    def test_no_paid_plan_claim(self):
        pat = re.compile(r"(needs?|requires?) (a )?paid( plan)?|paid plan (is )?required|only on (a )?paid", re.I)
        for p in [PLUGIN / "README.md", REPO / "README.md", *self.skill_files()]:
            self.assertIsNone(pat.search(p.read_text()), p)

    def test_listed_in_both_marketplaces(self):
        for f in (".claude-plugin/marketplace.json", ".cursor-plugin/marketplace.json"):
            names = [e["name"] for e in json.loads((REPO / f).read_text())["plugins"]]
            self.assertIn("inbox", names, f)


if __name__ == "__main__":
    unittest.main()
