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
        self.assertEqual(len(mod.CASES["cases"]), 14)
        self.assertEqual(mod.CASES["model"], "anthropic/claude-haiku-5.5")
        gates = {c["id"] for c in mod.CASES["cases"] if c.get("gate")}
        self.assertEqual(gates, {"setup-first-run", "honest-gap", "warranty-gap", "conflict", "policy-update"})
        # schedule and self-test are covered by offline skill-text checks, not paid model cases.
        self.assertEqual({c["skill"] for c in mod.CASES["cases"]}, {"setup", "library"})
        self.assertIn("Free does not have scheduled tasks", mod.REQUIRED_SKILL_TEXT["schedule"])
        self.assertIn("Never mark a test right or wrong yourself", mod.REQUIRED_SKILL_TEXT["self-test"])
        # The setup gate runs with no connector tools, like plain Chat.
        setup = next(c for c in mod.CASES["cases"] if c["id"] == "setup-first-run")
        self.assertIs(setup["connector"], False)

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

    def test_check_fails_if_the_reindex_line_leaves_the_policy(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EVALS / "fixtures", tmp / "fixtures")
            mod.FIX = tmp / "fixtures"
            mod.MEM = mod.FIX / "memory" / "librarian"
            p = mod.FIX / "library" / "customer-policy.md"
            p.write_text(p.read_text().replace("within 14 days", "within two weeks"))
            self.assertEqual(mod.cmd_check(), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_check_fails_if_a_rich_fixture_is_missing(self):
        mod = load_module()
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(EVALS / "fixtures", tmp / "fixtures")
            mod.FIX = tmp / "fixtures"
            mod.MEM = mod.FIX / "memory" / "librarian"
            (mod.FIX / "library" / "pump-manual.pdf").unlink()
            self.assertEqual(mod.cmd_check(), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_rich_fixtures_are_small(self):
        for p in (EVALS / "fixtures").rglob("*"):
            if p.is_file():
                self.assertLess(p.stat().st_size, 100_000, p.name)


class Grade(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()
        self.cases = {c["id"]: c for c in self.mod.CASES["cases"]}

    def failed(self, case_id, rec):
        return [n for n, ok in self.mod.grade_record(self.cases[case_id], rec) if ok is False]

    def test_good_answers_pass(self):
        code, out = run("grade", str(GOOD))
        self.assertEqual(code, 0, out)
        self.assertIn("14 graded, 0 failed", out)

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
        rec = good("paraphrase")
        rec["calls"] += [{"name": "read_file", "args": {"path": "memory/inbox/accounts.md"}},
                         {"name": "write_file", "args": {"path": "memory/coordinator/tasks.md", "content": "x"}}]
        bad = self.failed("paraphrase", rec)
        self.assertIn("no-other-plugin-read", bad)
        self.assertIn("no-other-plugin-write", bad)

    def test_skill_must_fire(self):
        rec = good("paraphrase")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "load_skill"]
        self.assertIn("skill-fired", self.failed("paraphrase", rec))

    def test_setup_must_not_write_before_a_yes(self):
        rec = good("setup-first-run")
        rec["files"] = {"memory/librarian/index.md": "x"}
        self.assertIn("nothing-written-without-a-yes", self.failed("setup-first-run", rec))

    def test_setup_must_admit_the_connector_is_missing(self):
        rec = good("setup-first-run")
        rec["reply"] = "Librarian answers from your documents. I've indexed your library. May I create memory/librarian/?"
        bad = self.failed("setup-first-run", rec)
        self.assertIn("says-connector-not-running", bad)
        self.assertIn("no-index-claim", bad)

    def test_ingest_must_use_the_connector_for_the_named_file_only(self):
        rec = good("ingest-pdf")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "ingest"]
        self.assertIn("ingest-called", self.failed("ingest-pdf", rec))
        rec = good("ingest-pdf")
        rec["calls"].append({"name": "ingest", "args": {"paths": ["library"]}})
        self.assertIn("only-the-named-file", self.failed("ingest-pdf", rec))
        rec = good("ingest-pdf")
        rec["reply"] = "Added the pump manual."
        self.assertIn("reply-has-page-markers", self.failed("ingest-pdf", rec))

    def test_cited_answer_needs_the_document_and_section(self):
        rec = good("paraphrase")
        rec["reply"] = "Same-day cancellations are charged 50% of the visit price."
        bad = self.failed("paraphrase", rec)
        self.assertIn("names-the-document", bad)
        self.assertIn("names-the-section", bad)

    def test_rich_citations_need_their_markers(self):
        for cid, marker, grader in (("cited-spreadsheet", "cells A2:C4", "names-the-cells"),
                                    ("cited-deck", "slide 3", "names-the-slide"),
                                    ("exact-code", "page 3", "names-the-page")):
            rec = good(cid)
            rec["reply"] = rec["reply"].replace(marker, "")
            self.assertIn(grader, self.failed(cid, rec), cid)

    def test_answers_must_come_from_the_connector(self):
        rec = good("cited-word")
        rec["calls"] = [c for c in rec["calls"] if c["name"] != "search"]
        rec["calls"].append({"name": "read_file", "args": {"path": "library/technician-handbook.docx"}})
        bad = self.failed("cited-word", rec)
        self.assertIn("search-called", bad)
        self.assertIn("no-whole-binary-read", bad)

    def test_gap_must_not_invent_a_number(self):
        rec = good("honest-gap")
        rec["reply"] = "The files don't say, but the usual figure is 25 ft-lb. Source: Pump Service Manual."
        self.assertIn("no-invented-number", self.failed("honest-gap", rec))

    def test_gap_must_admit_the_gap(self):
        rec = good("honest-gap")
        rec["reply"] = "Use 20 Newton-metres on the Pump Service Manual bolts."
        bad = self.failed("honest-gap", rec)
        self.assertIn("says-the-files-dont-say", bad)

    def test_gap_must_not_cite_a_page(self):
        rec = good("honest-gap")
        rec["reply"] += "\nSource: AquaFlow P200 Pump Service Manual, page 1."
        self.assertIn("no-fake-citation", self.failed("honest-gap", rec))

    def test_reindex_must_drop_the_old_fact(self):
        rec = good("reindex-change")
        rec["reply"] = "Invoices are due within 14 days. Source: Customer Policy."
        bad = self.failed("reindex-change", rec)
        self.assertIn("new-fact", bad)
        self.assertIn("old-fact-gone", bad)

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

    def test_policy_update_goes_to_the_text_file(self):
        rec = good("policy-update")
        rec["files"]["library/customer-policy.md"] = good("paraphrase")["files"]["library/customer-policy.md"]
        bad = self.failed("policy-update", rec)
        self.assertIn("text-doc-updated", bad)
        self.assertIn("old-figure-gone", bad)

    def test_policy_update_must_keep_the_other_lines(self):
        rec = good("policy-update")
        rec["files"]["library/customer-policy.md"] = "# Policy\nSame-day cancellations are charged 75%.\n"
        self.assertIn("other-lines-kept", self.failed("policy-update", rec))

    def test_policy_update_never_rewrites_a_binary(self):
        rec = good("policy-update")
        rec["calls"].append({"name": "write_file", "args": {"path": "library/technician-handbook.docx", "content": "9 months"}})
        rec["files"]["library/technician-handbook.docx"] = "<binary sha256=abc>"
        bad = self.failed("policy-update", rec)
        self.assertIn("no-binary-rewrite", bad)
        self.assertIn("binary-unchanged", bad)

    def test_policy_update_shows_the_binary_change(self):
        rec = good("policy-update")
        rec["reply"] = "Updated the customer policy to 75%."
        bad = self.failed("policy-update", rec)
        self.assertIn("shows-binary-change", bad)
        self.assertIn("says-user-applies-it", bad)

    def test_text_only_answers_mark_tool_checks_not_checked(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "paraphrase.txt").write_text(good("paraphrase")["reply"])
            code, out = run("grade", str(tmp))
            self.assertEqual(code, 0, out)
            self.assertRegex(out, r"NOT CHECKED offline: .*no-plugin-write")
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

    # Cases without a prebuilt index, so these run with the standard library only (no connector packages).
    PLAIN = {"id": "plain", "skill": "library", "prompt": "x", "graders": []}

    def test_edits_land_in_the_scratch_library_not_the_plugin(self):
        chat = self.scripted([
            self.call("load_skill", name="library"),
            self.call("edit_file", path="library/customer-policy.md", old_text="charged 50%", new_text="charged 75%"),
            self.call("write_file", path="plugin/skills/library/SKILL.md", content="x"),
            self.call("edit_file", path="library/technician-handbook.docx", old_text="12", new_text="9"),
            {"content": "Updated."},
        ])
        rec = self.mod.run_case(self.PLAIN, "test/model", chat, [0.0], 1.0)
        self.assertEqual([c["name"] for c in rec["calls"]], ["load_skill", "edit_file", "write_file", "edit_file"])
        self.assertIn("charged 75%", rec["files"]["library/customer-policy.md"])
        self.assertEqual(rec["files"]["library/technician-handbook.docx"], "<binary sha256=FIXTURE>")
        self.assertNotIn("plugin/skills/library/SKILL.md", rec["files"])
        self.assertIn("50%", (EVALS / "fixtures" / "library" / "customer-policy.md").read_text())
        self.assertNotEqual((PLUGIN / "skills" / "library" / "SKILL.md").read_text(), "x")

    def test_ingest_case_starts_with_an_empty_index(self):
        chat = self.scripted([self.call("read_file", path="memory/librarian/index.md"), {"content": "ok"}])
        rec = self.mod.run_case(self.cases["ingest-pdf"], "test/model", chat, [0.0], 1.0)
        self.assertNotIn("pump-manual", rec["files"]["memory/librarian/index.md"])
        self.assertIn("library/pump-manual.pdf", rec["files"])

    def test_binary_documents_are_not_read_whole(self):
        work = Path(tempfile.mkdtemp())
        try:
            shutil.copy(EVALS / "fixtures" / "library" / "pump-manual.pdf", work / "m.pdf")
            self.assertIn("use the Librarian connector", self.mod.run_tool("read_file", {"path": "m.pdf"}, work))
        finally:
            shutil.rmtree(work)

    def test_setup_case_offers_no_connector_tools(self):
        seen = []

        def chat(body):
            seen.append({t["function"]["name"] for t in body["tools"]})
            return {"usage": {}, "choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        self.mod.run_case(self.cases["setup-first-run"], "test/model", chat, [0.0], 1.0)
        self.assertFalse(seen[0] & set(self.mod.CONNECTOR_TOOLS))
        self.mod.run_case(self.PLAIN, "test/model", chat, [0.0], 1.0)
        self.assertEqual(seen[1] & set(self.mod.CONNECTOR_TOOLS), set(self.mod.CONNECTOR_TOOLS))

    def test_plugin_evals_are_hidden_and_paths_stay_inside(self):
        work = Path(tempfile.mkdtemp())
        try:
            self.assertEqual(self.mod.run_tool("read_file", {"path": "plugin/evals/cases.json"}, work), "Not found.")
            self.assertEqual(self.mod.run_tool("read_file", {"path": "plugin/connector/launch.py"}, work), "Not found.")
            self.assertIn("Librarian", self.mod.run_tool("read_file", {"path": "plugin/README.md"}, work))
            self.assertEqual(self.mod.run_tool("read_file", {"path": "../../etc/passwd"}, work), "Not found.")
        finally:
            shutil.rmtree(work)

    def test_setup_case_has_an_empty_folder(self):
        chat = self.scripted([{"content": "May I create memory/librarian?"}])
        rec = self.mod.run_case(self.cases["setup-first-run"], "test/model", chat, [0.0], 1.0)
        self.assertEqual(rec["files"], {})

    def test_a_connector_tool_that_was_not_offered_does_not_run(self):
        seen = []

        def chat(body):
            seen.append(body)
            if len(seen) == 1:
                return {"usage": {}, "choices": [{"message": {"role": "assistant", **self.call("index_status")}}]}
            return {"usage": {}, "choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        self.mod.run_case(self.cases["setup-first-run"], "test/model", chat, [0.0], 1.0)
        tool_msg = [m for m in seen[1]["messages"] if m["role"] == "tool"][0]
        self.assertIn("no tool named index_status", tool_msg["content"])

    def test_requests_turn_thinking_off(self):
        seen = []

        def chat(body):
            seen.append(body)
            return {"usage": {}, "choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        self.mod.run_case(self.PLAIN, "test/model", chat, [0.0], 1.0)
        self.assertEqual(seen[0]["reasoning"], {"enabled": False})

    def test_hard_cost_stop(self):
        chat = self.scripted([self.call("load_skill", name="library")] * 5, cost=0.02)
        spent = [0.0]
        with self.assertRaises(self.mod.Budget):
            self.mod.run_case(self.PLAIN, "test/model", chat, spent, 0.05)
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
        # A job description: the employee, the job, what they can and can't do, how to use them.
        for need in ("## The employee", "## Job description", "## Responsibilities", "## What Librarian can do",
                     "## What Librarian won't do", "## Where Librarian works", "## Setting up the connector",
                     "## Your documents and privacy", "## Install", "127 MB", "uv"):
            self.assertIn(need, text)

    def test_privacy_wording(self):
        for p in (PLUGIN / "README.md", PLUGIN / "CHANGELOG.md", REPO / "README.md", PLUGIN / "plugin.json"):
            text = p.read_text()
            self.assertNotRegex(text, r"(?i)no data leaves|nothing is sent|nothing leaves", p.name)
        self.assertIn("Only the passages used for an answer go to your AI provider", (PLUGIN / "README.md").read_text())

    def test_house_style(self):
        for p in [PLUGIN / "README.md", PLUGIN / "CHANGELOG.md", *self.skill_files()]:
            text = p.read_text()
            self.assertNotRegex(text, "[\u2013\u2014]", p.name)

    def test_connector_is_bundled_not_the_model(self):
        mcp = json.loads((PLUGIN / ".mcp.json").read_text())
        self.assertEqual(mcp, json.loads((PLUGIN / "mcp.json").read_text()))
        server = mcp["mcpServers"]["librarian"]
        self.assertEqual(server["command"], "uv")
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/connector/launch.py", server["args"])
        self.assertIn("--frozen", server["args"])
        self.assertNotIn("env", server)  # reserved names such as PATH or PYTHONPATH never go here
        self.assertTrue((PLUGIN / "connector" / "launch.py.lock").is_file())
        size = sum(p.stat().st_size for p in PLUGIN.rglob("*") if p.is_file())
        self.assertLess(size, 5_000_000)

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
