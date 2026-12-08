"""E23b: the installer selects OpenCode, Claude Code or both and removes only what it installed."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "install-local.py"
STATE = ".desatranquia-local"


class AgentSelectionTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="desatranquia-agents-")
        self.addCleanup(folder.cleanup)
        self.target = Path(folder.name) / "project"
        self.target.mkdir()
        (self.target / "notes.txt").write_text("existing work")
        self.baseline = self.snapshot()

    def snapshot(self):
        return {str(path.relative_to(self.target)): path.read_bytes() if path.is_file() else None
                for path in self.target.rglob("*")}

    def run_cli(self, *args, code=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), *args, "--target", str(self.target)],
                                capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_default_without_terminal_is_opencode_only(self):
        self.run_cli("install", "--yes")
        self.assertTrue((self.target / ".opencode/opencode.jsonc").exists())
        self.assertFalse((self.target / ".claude").exists())

    def test_claude_code_only_installs_and_rolls_back(self):
        self.run_cli("install", "--agents", "claude-code", "--yes")
        self.assertFalse((self.target / ".opencode").exists())
        self.assertFalse((self.target / "CONSTITUTION.md").exists())
        self.assertEqual((self.target / ".claude/rules/desatranquia-constitution.md").read_bytes(),
                         (ROOT / "CONSTITUTION.md").read_bytes())
        installed = self.snapshot()
        self.run_cli("install", "--agents", "claude-code", "--yes")
        self.assertEqual(self.snapshot(), installed)
        self.run_cli("rollback", "--yes")
        self.assertEqual(self.snapshot(), self.baseline)

    def test_both_agents_install_and_roll_back_together(self):
        self.assertIn("Claude Code", self.run_cli("install", "--agents", "opencode,claude-code", "--dry-run"))
        self.run_cli("install", "--agents", "all", "--yes")
        self.assertTrue((self.target / ".opencode/opencode.jsonc").exists())
        self.assertTrue((self.target / ".claude/settings.json").exists())
        self.run_cli("rollback", "--yes")
        self.assertEqual(self.snapshot(), self.baseline)

    def test_changing_the_selection_requires_rollback_first(self):
        self.run_cli("install", "--agents", "opencode", "--yes")
        installed = self.snapshot()
        self.assertIn("rollback", self.run_cli("install", "--agents", "all", "--yes", code=1))
        self.assertEqual(self.snapshot(), installed)

    def test_unknown_agent_and_rollback_with_agents_are_rejected(self):
        self.run_cli("install", "--agents", "cursor", "--yes", code=1)
        self.run_cli("rollback", "--agents", "all", "--yes", code=1)
        self.assertEqual(self.snapshot(), self.baseline)

    def test_existing_claude_settings_are_a_collision(self):
        settings = self.target / ".claude/settings.json"
        settings.parent.mkdir()
        settings.write_text('{"model": "mine"}')
        before = self.snapshot()
        self.assertIn(".claude/settings.json", self.run_cli("install", "--agents", "claude-code", "--yes", code=1))
        self.assertEqual(self.snapshot(), before)

    def test_generated_claude_profile(self):
        self.run_cli("install", "--agents", "claude-code", "--yes")
        agents = self.target / ".claude/agents"
        names = sorted(path.stem for path in agents.glob("*.md"))
        self.assertEqual(len(names), 7)
        for path in agents.glob("*.md"):
            head = re.fullmatch(r"---\n(.*?)\n---\n.*", path.read_text(), re.S).group(1)
            self.assertIn(f"name: {path.stem}", head)
            tools = re.search(r"^tools: (.+)$", head, re.M).group(1)
            if path.stem == "desatranquia-tech-lead":
                self.assertTrue(all(f"Agent(" in tools and name in tools for name in names if name != path.stem))
                self.assertNotIn("Edit", tools)
            elif path.stem in {"desatranquia-developer", "desatranquia-test-engineer"}:
                self.assertIn("Edit", tools)
            else:
                self.assertNotRegex(tools, r"Edit|Write|Bash")
        self.assertIn("`tests/*`", (agents / "desatranquia-test-engineer.md").read_text())
        settings = json.loads((self.target / ".claude/settings.json").read_text())
        self.assertEqual(settings["agent"], "desatranquia-tech-lead")
        for rule in ("Bash(git push *)", "Bash(rm *)", "Read(**/*.env)", "Edit(CONSTITUTION.md)"):
            self.assertIn(rule, settings["permissions"]["deny"])


if __name__ == "__main__":
    unittest.main()
