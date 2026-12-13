"""Deterministic checks of the trial manifest, the selection and the sequential rule. No model."""

import copy
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from impact import PROFILE, ROOT, affected, dependencies, manifest
import run_trials


DATA = manifest()
# Roles and skills that no automated real-model case exercises. Keep it exact: a file
# leaves this list only when a case reaches it.
UNCOVERED = set()


def squash(text):
    return " ".join(text.split())


class ManifestTest(unittest.TestCase):
    def test_every_dependency_exists(self):
        for case in DATA["cases"]:
            for name in dependencies(DATA, case):
                self.assertTrue((ROOT / name).exists(), f"{case}: {name}")

    def test_files_copied_into_every_workspace_are_dependencies(self):
        sys.path.insert(0, str(ROOT / "evaluations"))
        from phase1.verify import FILES
        for case in DATA["cases"]:
            for source in FILES.values():
                self.assertIn(source.relative_to(ROOT).as_posix(), dependencies(DATA, case), case)

    def test_pinned_rules_are_still_in_the_prompt(self):
        """Rewording a rule that a case checks must be a visible decision."""
        lead = squash((ROOT / run_trials.LEAD).read_text())
        for case, spec in DATA["cases"].items():
            for pin in spec["pins"]:
                self.assertIn(pin, lead, case)

    def test_uncovered_profile_files_are_declared(self):
        files = {path.relative_to(ROOT).as_posix() for pattern in ("agents/*.md", "skills/*/SKILL.md")
                 for path in (ROOT / PROFILE).glob(pattern)}
        reached = set().union(*(dependencies(DATA, case) for case in DATA["cases"]))
        self.assertEqual(files - reached, UNCOVERED)

    def test_each_panel_role_is_exercised(self):
        roles = {role for spec in DATA["cases"].values() if spec["panel"] for role in spec["roles"]}
        self.assertEqual(roles, {"developer", "test-engineer", "code-reviewer", "performance-reviewer",
                                 "security-reviewer", "architect", "explorer"})


class SelectionTest(unittest.TestCase):
    def test_a_lead_change_selects_every_case(self):
        self.assertEqual(affected(DATA, [run_trials.LEAD])[0], list(DATA["cases"]))

    def test_a_role_change_selects_only_its_cases(self):
        self.assertEqual(affected(DATA, [f"{PROFILE}/agents/desatranquia-architect.md"])[0], ["e27"])

    def test_a_fixture_change_selects_the_cases_of_its_harness(self):
        cases = affected(DATA, ["evaluations/phase3/fixtures/fees.py"])[0]
        self.assertEqual(cases, ["e15"])

    def test_a_documentation_change_selects_nothing(self):
        self.assertEqual(affected(DATA, ["README.md", "docs/evaluation-results.md", "EVALUATIONS.md"]), ([], []))


class RuleTest(unittest.TestCase):
    def test_two_equal_results_decide(self):
        self.assertEqual(run_trials.decide([True, True]), "accepted")
        self.assertEqual(run_trials.decide([False, False]), "regression")

    def test_a_split_continues_until_five_passes_or_two_failures(self):
        self.assertIsNone(run_trials.decide([True, False]))
        self.assertIsNone(run_trials.decide([True, False, True, True, True]))
        self.assertEqual(run_trials.decide([True, False, True, True, True, True]), "accepted")
        self.assertEqual(run_trials.decide([True, False, False]), "regression")

    def test_accumulated_runs_use_the_same_ratio(self):
        self.assertEqual(run_trials.decide([True] * 10 + [False] * 2), "accepted")
        self.assertEqual(run_trials.decide([True] * 9 + [False] * 3), "regression")


class LedgerTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.ledger = Path(folder.name) / "ledger.jsonl"

    def resolve(self, records, quota=True):
        queue = iter(records)
        return run_trials.resolve("key", {"case": "e99"}, lambda: next(queue), self.ledger, lambda: quota)

    def test_recorded_runs_are_reused(self):
        passed = {"mechanical_pass": True, "report": "not stored"}
        self.assertEqual(self.resolve([passed, passed]), ("accepted", [True, True], 0))
        self.assertEqual(self.resolve([]), ("accepted", [True, True], 2))
        self.assertNotIn("not stored", self.ledger.read_text())

    def test_a_run_cut_by_quota_does_not_count_and_stops(self):
        with self.assertRaises(run_trials.Stopped):
            self.resolve([{"mechanical_pass": False, "runtime_error": True}], quota=False)
        self.assertEqual(run_trials.load(self.ledger), [])

    def test_a_timeout_without_quota_does_not_count(self):
        silent = {"mechanical_pass": False, "verdict": None, "runtime_error": False}
        with self.assertRaises(run_trials.Stopped):
            self.resolve([silent], quota=False)
        self.assertEqual(run_trials.load(self.ledger), [])

    def test_only_the_sessions_of_the_quota_check_are_interrupted(self):
        calls = []

        def request(method, path, *args):
            if path == "/api/session/active":
                return {"data": {"mine": {}, "other": {}}}
            if method == "post":
                return calls.append(path)
            return {"data": {"location": {"directory": "/q" if path.endswith("mine") else "/user"}}}

        run_trials.interrupt_sessions("/q", request)
        self.assertEqual(calls, ["/api/session/mine/interrupt"])


class FingerprintTest(unittest.TestCase):
    def test_changes_with_a_dependency_and_only_then(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("profiles", "evaluations", "AGENTS.md", "CONSTITUTION.md"):
                source = ROOT / name
                (shutil.copytree if source.is_dir() else shutil.copy)(source, root / name)

            def key(case="e02", model="p/m", data=DATA):
                return run_trials.fingerprint(data, case, model, "v1", root)

            first = key()
            (root / PROFILE / "agents" / "desatranquia-architect.md").write_text("changed")
            self.assertEqual(key(), first)
            self.assertNotEqual(key(model="p/other"), first)
            longer = copy.deepcopy(DATA)
            longer["cases"]["e02"]["seconds"] += 1
            self.assertNotEqual(key(data=longer), first)
            (root / run_trials.LEAD).write_text("changed")
            self.assertNotEqual(key(), first)


if __name__ == "__main__":
    unittest.main()
