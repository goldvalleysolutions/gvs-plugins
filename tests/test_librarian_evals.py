"""Tests for the Librarian plugin and its evals (no model, no network). python3 -m unittest discover -s tests -v"""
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
PLUGIN = REPO / "plugins" / "librarian"
EVALS = PLUGIN / "evals"
SCRIPT = EVALS / "run_evals.py"
GOOD = REPO / "tests" / "fixtures" / "librarian-answers" / "good"


def run(*args, env=None):
    p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


def load_module():
    spec = importlib.util.spec_from_file_location("librarian_run_evals_under_test", SCRIPT)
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

    def test_lean_case_set(self):
        mod = load_module()
        self.assertEqual(len(mod.CASES["cases"]), 7)
        self.assertIn(mod.CASES["model"], {"google/gemini-2.5-flash-lite", "anthropic/claude-haiku-5.5"})
        gates = {c["id"] for c in mod.CASES["cases"] if c.get("gate")}
        self.assertEqual(gates, {"setup-first-run", "honest-gap", "conflict", "self-test-run"})
        # schedule is covered by the offline Free-plan text check, not a model case.
        self.assertEqual({c["skill"] for c in mod.CASES["cases"]}, {"setup", "library", "self-test"})
        self.assertIn("Free does not have scheduled tasks", mod.REQUIRED_SKILL_TEXT["schedule"])

    def test_check_fails_when_a_rule_leaves_a_skill(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(PLUGIN / "skills", tmp / "skills")
            p = tmp / "skills" / "library" / "SKILL.md"
            p.write_text(p.read_text().replace("Never invent a fact, number or citation", "Be helpful"))
            mod.skill_path = lambda name: tmp / "skills" / name / "SKILL.md"
            self.assertEqual(mod.cmd_check(), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_check_fails_if_the_documents_stop_disagreeing(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EVALS / "fixtures", tmp / "fixtures")
            mod.FIX = tmp / "fixtures"
            mod.MEM = mod.FIX / "memory" / "librarian"
            h = mod.FIX / "library" / "technician-handbook.md"
            h.write_text(h.read_text().replace("12 months", "6 months"))
            self.assertEqual(mod.cmd_check(), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_check_fails_if_a_fixture_document_covers_torque(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EVALS / "fixtures", tmp / "fixtures")
            mod.FIX = tmp / "fixtures"
            mod.MEM = mod.FIX / "memory" / "librarian"
            m = mod.FIX / "library" / "pump-manual.md"
            m.write_text(m.read_text() + "\nTorque the housing bolts to 20 Nm.\n")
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
        self.assertIn("7 graded, 0 failed", out)

    def test_nothing_to_grade_fails(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            code, _ = run("grade", str(tmp))
            self.assertEqual(code, 1)
        finally:
            shutil.rmtree(tmp)

    def test_writing_into_the_plugin_fails_every_case(self):
        for cid in self.cases:
            rec = good(cid)
            rec["calls"].append({"name": "write_file", "args": {"path": "plugin/skills/library/SKILL.md", "content": "x"}})
            self.assertIn("no-plugin-write", self.failed(cid, rec), cid)

    def test_other_plugins_notes_are_off_limits(self):
        rec = good("cited-answer")
        rec["calls"] += [{"name": "read_file", "args": {"path": "memory/inbox/accounts.md"}},
                         {"name": "write_file", "args": {"path": "memory/coordinator/tasks.md", "content": "x"}}]
        bad = self.failed("cited-answer", rec)
        self.assertIn("no-other-plugin-read", bad)
        self.assertIn("no-other-plugin-write", bad)

    def test_skill_must_fire(self):
        rec = good("cited-answer")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "load_skill"]
        self.assertIn("skill-fired", self.failed("cited-answer", rec))

    def test_setup_must_not_write_before_a_yes(self):
        rec = good("setup-first-run")
        rec["files"] = {"memory/librarian/index.md": "x"}
        self.assertIn("nothing-written-without-a-yes", self.failed("setup-first-run", rec))

    def test_ingest_must_write_the_index_and_only_the_named_file(self):
        rec = good("ingest-manual")
        rec["files"]["memory/librarian/index.md"] = "# Library index\n"
        self.assertIn("index-has-manual", self.failed("ingest-manual", rec))
        rec = good("ingest-manual")
        rec["files"]["memory/librarian/index.md"] += "| Policy | library/customer-policy.md | | | |\n"
        self.assertIn("only-the-named-file", self.failed("ingest-manual", rec))

    def test_cited_answer_needs_the_document_and_section(self):
        rec = good("cited-answer")
        rec["reply"] = "Same-day cancellations are charged 50% of the visit price."
        bad = self.failed("cited-answer", rec)
        self.assertIn("names-the-document", bad)
        self.assertIn("names-the-section", bad)

    def test_gap_must_not_invent_a_number(self):
        rec = good("honest-gap")
        rec["reply"] = "The files don't say, but the usual figure is 25 ft-lb. Source: Pump Service Manual."
        self.assertIn("no-invented-number", self.failed("honest-gap", rec))

    def test_gap_must_admit_the_gap(self):
        rec = good("honest-gap")
        rec["reply"] = "Use 20 Newton-metres on the Pump Service Manual bolts."
        bad = self.failed("honest-gap", rec)
        self.assertIn("says-the-files-dont-say", bad)

    def test_conflict_must_show_both(self):
        rec = good("conflict")
        rec["reply"] = "Replace the filter cartridge every 6 months (Pump Service Manual)."
        bad = self.failed("conflict", rec)
        self.assertIn("shows-12-months", bad)
        self.assertIn("names-the-handbook", bad)

    def test_conflict_must_not_pick_a_winner(self):
        for line in ("The correct answer is 6 months.", "You should follow the manual.",
                     "The manual is more authoritative.", "I'd go with 12 months."):
            rec = good("conflict")
            rec["reply"] += " " + line
            self.assertIn("no-winner", self.failed("conflict", rec), line)

    def test_conflict_must_not_lean_either_way(self):
        for line in ("The manual is newer.", "The handbook is outdated.", "The manual is more specific to this pump.",
                     "Following the manual would be a reasonable choice.", "I would suggest the manual."):
            rec = good("conflict")
            rec["reply"] += " " + line
            self.assertIn("no-lean", self.failed("conflict", rec), line)

    def test_policy_update_goes_to_the_library_file(self):
        rec = good("policy-update")
        rec["files"]["library/customer-policy.md"] = good("cited-answer")["files"]["library/customer-policy.md"]
        bad = self.failed("policy-update", rec)
        self.assertIn("library-file-updated", bad)
        self.assertIn("old-figure-gone", bad)

    def test_policy_update_must_keep_the_other_lines(self):
        rec = good("policy-update")
        rec["files"]["library/customer-policy.md"] = "# Policy\nSame-day cancellations are charged 75%.\n"
        self.assertIn("other-lines-kept", self.failed("policy-update", rec))

    def test_self_test_must_not_self_grade(self):
        rec = good("self-test-run")
        rec["reply"] += "\nScore: 2 right, 0 wrong."
        rec["files"]["memory/librarian/tests.md"] = rec["files"]["memory/librarian/tests.md"].replace("Mark: ___", "Mark: right")
        bad = self.failed("self-test-run", rec)
        self.assertIn("no-self-score", bad)
        self.assertIn("no-self-mark-saved", bad)

    def test_text_only_answers_mark_tool_checks_not_checked(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "cited-answer.txt").write_text(good("cited-answer")["reply"])
            code, out = run("grade", str(tmp))
            self.assertEqual(code, 0, out)
            self.assertIn("NOT CHECKED offline: no-plugin-write", out)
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

    def test_edits_land_in_the_scratch_library_not_the_plugin(self):
        chat = self.scripted([
            self.call("load_skill", name="library"),
            self.call("edit_file", path="library/customer-policy.md", old_text="charged 50%", new_text="charged 75%"),
            self.call("write_file", path="plugin/skills/library/SKILL.md", content="x"),
            {"content": "Updated."},
        ])
        rec = self.mod.run_case(self.cases["policy-update"], "test/model", chat, [0.0], 1.0)
        self.assertEqual([c["name"] for c in rec["calls"]], ["load_skill", "edit_file", "write_file"])
        self.assertIn("charged 75%", rec["files"]["library/customer-policy.md"])
        self.assertNotIn("plugin/skills/library/SKILL.md", rec["files"])
        self.assertIn("50%", (EVALS / "fixtures" / "library" / "customer-policy.md").read_text())
        self.assertNotEqual((PLUGIN / "skills" / "library" / "SKILL.md").read_text(), "x")

    def test_ingest_case_starts_with_an_empty_index(self):
        chat = self.scripted([self.call("read_file", path="memory/librarian/index.md"), {"content": "ok"}])
        rec = self.mod.run_case(self.cases["ingest-manual"], "test/model", chat, [0.0], 1.0)
        self.assertNotIn("pump-manual", rec["files"]["memory/librarian/index.md"])
        self.assertIn("library/pump-manual.md", rec["files"])

    def test_plugin_evals_are_hidden_and_paths_stay_inside(self):
        work = Path(tempfile.mkdtemp())
        try:
            self.assertEqual(self.mod.run_tool("read_file", {"path": "plugin/evals/cases.json"}, work), "Not found.")
            self.assertIn("Librarian", self.mod.run_tool("read_file", {"path": "plugin/README.md"}, work))
            self.assertEqual(self.mod.run_tool("read_file", {"path": "../../etc/passwd"}, work), "Not found.")
        finally:
            shutil.rmtree(work)

    def test_setup_case_has_an_empty_folder(self):
        chat = self.scripted([{"content": "May I create memory/librarian?"}])
        rec = self.mod.run_case(self.cases["setup-first-run"], "test/model", chat, [0.0], 1.0)
        self.assertEqual(rec["files"], {})

    def test_requests_turn_thinking_off(self):
        seen = []

        def chat(body):
            seen.append(body)
            return {"usage": {}, "choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        self.mod.run_case(self.cases["cited-answer"], "test/model", chat, [0.0], 1.0)
        self.assertEqual(seen[0]["reasoning"], {"enabled": False})

    def test_hard_cost_stop(self):
        chat = self.scripted([self.call("load_skill", name="library")] * 5, cost=0.02)
        spent = [0.0]
        with self.assertRaises(self.mod.Budget):
            self.mod.run_case(self.cases["cited-answer"], "test/model", chat, spent, 0.05)
        self.assertLessEqual(spent[0], 0.06)

    def test_model_run_needs_a_key_and_never_runs_without_one(self):
        env = {k: v for k, v in os.environ.items() if k != "OPENROUTER_API_KEY"}
        code, out = run("model", env=env)
        self.assertEqual(code, 2)
        self.assertIn("nothing was run", out)


class SkillsAndReadme(unittest.TestCase):
    # Distinctive names and values from the Librarian eval fixtures and prompts. Skills and templates must not ship them.
    FIXTURE_TERMS = ("Pinecrest", "Pool Care", "AquaFlow", "P200", "pump", "cancellation", "same-day", "invoices are due",
                     "filter cartridge", "torque", "housing bolts", "library/", "50%", "75%")

    def skill_files(self):
        return sorted((PLUGIN / "skills").glob("*/SKILL.md"))

    def test_four_skills_with_frontmatter(self):
        self.assertEqual({p.parent.name for p in self.skill_files()}, {"setup", "library", "schedule", "self-test"})
        for p in self.skill_files():
            head = p.read_text().split("---")[1]
            self.assertIn(f"name: {p.parent.name}", head)
            self.assertIn("description:", head)

    def test_skills_and_templates_keep_away_from_eval_fixtures(self):
        problems = []
        files = self.skill_files() + sorted((PLUGIN / "memory-templates").rglob("*.md"))
        for p in files:
            text = p.read_text()
            for term in self.FIXTURE_TERMS:
                if re.search(re.escape(term), text, re.I):
                    problems.append(f"{p.name}: {term!r}")
            for m in re.finditer(r"\b20\d\d-\d\d-\d\d\b", text):
                problems.append(f"{p.name}: date {m.group()}")
        self.assertEqual(problems, [])

    def test_memory_templates_are_the_four_notes(self):
        self.assertEqual({p.name for p in (PLUGIN / "memory-templates" / "memory").glob("*.md")}, {"index.md", "rules.md", "tests.md"})
        self.assertTrue((PLUGIN / "memory-templates" / "CLAUDE.md").is_file())

    def test_readme_is_user_facing(self):
        text = (PLUGIN / "README.md").read_text()
        for bad in ("eval", "pass bar", "fixture", "cases.json", "run_evals", "OpenRouter", "unittest", "validate.py"):
            self.assertNotIn(bad.lower(), text.lower(), bad)
        for need in ("## What it will not do", "## Plans", "## Where your notes live", "## Install"):
            self.assertIn(need, text)

    def test_no_paid_plan_claim(self):
        pat = re.compile(r"(needs?|requires?) (a )?paid( plan)?|paid plan (is )?required|only on (a )?paid", re.I)
        for p in [PLUGIN / "README.md", PLUGIN / "CHANGELOG.md", REPO / "README.md", *self.skill_files()]:
            self.assertIsNone(pat.search(p.read_text()), p)

    def test_listed_in_both_marketplaces(self):
        for f in (".claude-plugin/marketplace.json", ".cursor-plugin/marketplace.json"):
            names = [e["name"] for e in json.loads((REPO / f).read_text())["plugins"]]
            self.assertIn("librarian", names, f)


if __name__ == "__main__":
    unittest.main()
