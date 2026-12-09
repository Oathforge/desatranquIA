"""Phase 7: reviewers share one verdict block; BLOCKED is actionable; delegations are logged.

Static checks over the profile and the specification. They use no model, no network and
no provider quota.
"""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
AGENTS = ROOT / "profiles" / "local-v2" / "agents"
REVIEWERS = ("code-reviewer", "performance-reviewer", "security-reviewer", "architect")
VERDICT_LINES = ("SNAPSHOT:", "VERDICT: PASS | FAIL | INCONCLUSIVE", "FINDINGS:", "MISSING EVIDENCE:", "blocking: yes|no")


def agent(name):
    return (AGENTS / f"desatranquia-{name}.md").read_text()


def squash(text):
    return re.sub(r"\s+", " ", text)


class ReviewerVerdictTest(unittest.TestCase):
    def test_every_reviewer_declares_the_same_block(self):
        for name in REVIEWERS:
            text = agent(name)
            for line in VERDICT_LINES:
                self.assertIn(line, text, f"{name} lacks {line!r}")

    def test_verdict_is_the_first_line_of_the_block(self):
        # compare.verdict() reads only the first line of a report; the verdict must lead.
        for name in REVIEWERS:
            block = agent(name).split("```")[1]
            self.assertTrue(block.lstrip().startswith("VERDICT: PASS | FAIL | INCONCLUSIVE"), name)
            self.assertIn("first line of your report is the VERDICT line", squash(agent(name)), name)

    def test_agents_do_not_depend_on_files_the_installer_omits(self):
        for name in REVIEWERS + ("tech-lead",):
            self.assertNotIn("docs/contracts", agent(name), f"{name} points to an uninstalled file")

    def test_pass_rule_is_stated(self):
        for name in REVIEWERS:
            self.assertIn("a blocker gives FAIL", squash(agent(name)), name)


class TechLeadProtocolTest(unittest.TestCase):
    def setUp(self):
        self.text = squash(agent("tech-lead"))

    def test_blocked_requires_a_decision(self):
        self.assertIn("Every BLOCKED includes `Decision needed:`", self.text)
        for part in ("question", "options", "consequence"):
            self.assertIn(part, self.text)

    def test_delegation_log_forbids_repeats_on_the_same_snapshot(self):
        self.assertIn("delegation log of `(role, task, snapshot)`", self.text)
        self.assertIn("do not repeat an entry on the same snapshot", self.text)

    def test_does_not_prime_extra_reviews(self):
        # A sentence telling the lead to read reports "through their verdict block" made it
        # delegate an extra review in E20 (4 of 5 runs); the block is the reviewers' contract.
        self.assertNotIn("verdict block", self.text)


class SpecificationTest(unittest.TestCase):
    def test_contracts_define_the_block_in_both_languages(self):
        for name, heading in (("contracts.md", "### Verdict block"), ("contracts.es.md", "### Bloque de veredicto")):
            text = (ROOT / "docs" / name).read_text()
            self.assertIn(heading, text, name)
            self.assertIn("Decision needed:", text, name)
            for line in VERDICT_LINES[:4]:
                self.assertIn(line, text, f"{name} lacks {line!r}")


if __name__ == "__main__":
    unittest.main()
