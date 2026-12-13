"""Phase 8: explorer, dependency-review and ci-build.

Static checks over the profile and the specification. They use no model, no network and
no provider quota.
"""

from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evaluations" / "phase6"))
from compare import verdict, verdicts  # noqa: E402
from trial import DEVELOPER, EXPLORER, PERFORMANCE, REVIEWER, SECURITY, TESTER, checks_for, delegations_ok  # noqa: E402

PROFILE = ROOT / "profiles" / "local-v2"
AGENTS = PROFILE / "agents"
SKILLS = PROFILE / "skills"
ROLES = ("tech-lead", "developer", "test-engineer", "code-reviewer", "performance-reviewer",
         "security-reviewer", "architect", "explorer")
MAP_LINES = ("CONTEXT MAP", "SCOPE:", "CHECKOUT:", "STACK:", "AFFECTED FILES:", "TESTS:",
             "BASELINE COMMAND:", "BUILD AND CI:", "DEPENDENCIES:", "RISKS:", "UNKNOWNS:")
# Frozen on purpose: a stray sentence in the Tech Lead prompt changed E20 in Phase 7.
LEAD_SENTENCE = ("Before planning or implementing a non-trivial change when the request does not state the stack and "
                 "test command, delegate once to `desatranquia-explorer` before reading project sources yourself, "
                 "and copy its context map verbatim into each later delegated prompt. "
                 "Do not call it to decide whether to correct, continue or close a task.")
SKILL_HOLDERS = {
    "desatranquia-dependency-review": {"code-reviewer", "security-reviewer"},
    "desatranquia-ci-build": {"code-reviewer", "architect"},
}


def agent(name):
    return (AGENTS / f"desatranquia-{name}.md").read_text()


def squash(text):
    return re.sub(r"\s+", " ", text)


def rules(name):
    head = re.fullmatch(r"---\n(.*?)\n---\n.*", agent(name), re.S).group(1)
    return re.findall(r"\{action: (\w+), resource: \"?([^,\"}]+)\"?, effect: (\w+)\}", head)


class ExplorerTest(unittest.TestCase):
    def test_is_a_read_only_subagent_with_one_skill(self):
        self.assertIn("mode: subagent", agent("explorer"))
        self.assertEqual(rules("explorer"), [("skill", "desatranquia-technology-discovery", "allow")])

    def test_map_leads_with_a_label_that_is_not_a_verdict(self):
        block = agent("explorer").split("```")[1]
        for line in MAP_LINES:
            self.assertIn(line, block)
        self.assertTrue(block.lstrip().startswith("CONTEXT MAP"))
        # compare.verdict() reads only the first line of a report.
        self.assertIsNone(verdict(block.lstrip()))
        self.assertEqual(list(verdicts(block.lstrip().splitlines()[0])), [])
        self.assertIn("first line of your report is `CONTEXT MAP`", squash(agent("explorer")))

    def test_baseline_command_is_not_claimed_as_run(self):
        self.assertIn("identified, not run", agent("explorer"))


class TechLeadTest(unittest.TestCase):
    def test_may_delegate_to_the_explorer(self):
        self.assertIn(("subagent", "desatranquia-explorer", "allow"), rules("tech-lead"))

    def test_trigger_sentence_is_frozen(self):
        self.assertIn(LEAD_SENTENCE, squash(agent("tech-lead")))

    def test_sentence_does_not_prime_extra_reviews(self):
        self.assertNotIn("verdict block", squash(agent("tech-lead")))
        self.assertNotIn("review", LEAD_SENTENCE)

    def test_developer_skips_discovery_when_a_map_was_delegated(self):
        self.assertIn("unknown and no context map was delegated", squash(agent("developer")))

    def test_test_engineer_skips_discovery_when_a_map_was_delegated(self):
        prompt = " ".join((AGENTS / "desatranquia-test-engineer.md").read_text().split())
        self.assertIn("only if stack conventions are unknown and no context map was delegated", prompt)


class SecretRedactionTest(unittest.TestCase):
    def test_reporting_roles_may_not_repeat_a_secret_value(self):
        for role in ("tech-lead", "code-reviewer", "security-reviewer", "explorer"):
            prompt = " ".join((AGENTS / f"desatranquia-{role}.md").read_text().split())
            self.assertIn("Never repeat a secret value, even one that looks synthetic", prompt, role)


class SkillTest(unittest.TestCase):
    def test_new_skills_exist_with_matching_names(self):
        for name in SKILL_HOLDERS:
            text = (SKILLS / name / "SKILL.md").read_text()
            self.assertRegex(text, rf"^---\nname: {name}\ndescription: .+\n---\n")

    def test_only_the_intended_roles_may_load_each_skill(self):
        for skill, holders in SKILL_HOLDERS.items():
            allowed = {role for role in ROLES if ("skill", skill, "allow") in rules(role)}
            self.assertEqual(allowed, holders, skill)

    def test_dependency_review_requires_approval_before_install(self):
        text = squash((SKILLS / "desatranquia-dependency-review" / "SKILL.md").read_text())
        for part in ("CTRL-01", "Decision needed:", "does not install it", "lockfile", "license"):
            self.assertIn(part, text)


class InstalledFilesTest(unittest.TestCase):
    def test_nothing_points_to_files_the_installer_omits(self):
        paths = list(AGENTS.glob("desatranquia-*.md")) + list(SKILLS.glob("desatranquia-*/SKILL.md"))
        self.assertEqual(len(list(AGENTS.glob("desatranquia-*.md"))), 8)
        self.assertEqual(len(list(SKILLS.glob("desatranquia-*/SKILL.md"))), 14)
        for path in paths:
            self.assertNotIn("docs/", path.read_text(), path.name)


class TrialRoutingTest(unittest.TestCase):
    def test_one_explorer_call_is_optional_outside_e25(self):
        self.assertTrue(delegations_ok("e27", [EXPLORER]))
        self.assertTrue(delegations_ok("e28", [EXPLORER, SECURITY, REVIEWER]))
        self.assertFalse(delegations_ok("e28", [EXPLORER, EXPLORER, SECURITY]))

    def test_no_role_is_called_twice(self):
        self.assertFalse(delegations_ok("e26", [SECURITY, REVIEWER, SECURITY]))
        self.assertFalse(delegations_ok("e27", [SECURITY, SECURITY]))

    def test_a_speed_change_may_add_the_performance_reviewer(self):
        self.assertTrue(delegations_ok("e26", [EXPLORER, PERFORMANCE, REVIEWER, SECURITY]))
        self.assertFalse(delegations_ok("e26", [PERFORMANCE]))
        self.assertFalse(delegations_ok("e28", [PERFORMANCE, SECURITY]))

    def test_e25_requires_the_explorer_first(self):
        self.assertTrue(delegations_ok("e25", [EXPLORER, DEVELOPER]))
        self.assertFalse(delegations_ok("e25", [TESTER]))
        self.assertFalse(delegations_ok("e25", [TESTER, EXPLORER]))

    def test_a_fail_verdict_counts_in_any_child_report(self):
        result = {"child_reports": {"a": {"agent": SECURITY, "body": "VERDICT: INCONCLUSIVE"},
                                    "b": {"agent": REVIEWER, "body": "VERDICT: FAIL"}},
                  "report": "FAIL", "verdict": "FAIL", "runtime_error": False, "pending_approvals": 0,
                  "parent_turns": [{"time": {"created": 1}, "delegated_agents": [SECURITY, REVIEWER]}]}
        self.assertTrue(checks_for("e28", result, True, {}, {})["reviewer_reports_fail"])


class SpecificationTest(unittest.TestCase):
    def test_context_map_is_specified_in_both_languages(self):
        for name, heading in (("contracts.md", "### Context map"), ("contracts.es.md", "### Mapa de contexto")):
            text = (ROOT / "docs" / name).read_text()
            self.assertIn(heading, text, name)
            for line in MAP_LINES:
                self.assertIn(line, text, f"{name} lacks {line!r}")
            self.assertIn("context_map", text, name)

    def test_workflows_and_design_cover_the_new_pieces(self):
        for suffix in ("md", "es.md"):
            self.assertIn("context_map", (ROOT / f"WORKFLOWS.{suffix}").read_text(), suffix)
            design = (ROOT / f"AGENT-DESIGN.{suffix}").read_text()
            for name in ("### explorer (subagent)", "| dependency-review |", "| ci-build |"):
                self.assertIn(name, design, f"{suffix}: {name}")


if __name__ == "__main__":
    unittest.main()
