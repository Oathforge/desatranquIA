"""E23b: the installer selects OpenCode, Claude Code or both and removes only what it installed."""

import json
import os
from pathlib import Path
import pty
import re
import subprocess
import sys
import tempfile
import time
import unittest

import test_install as base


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
        self.assertEqual(len(names), 8)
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
        explorer = (agents / "desatranquia-explorer.md").read_text()
        self.assertIn("tools: Read, Grep, Glob\n", explorer)
        self.assertIn("  - desatranquia-technology-discovery", explorer)
        self.assertIn("`tests/*`", (agents / "desatranquia-test-engineer.md").read_text())
        settings = json.loads((self.target / ".claude/settings.json").read_text())
        self.assertEqual(settings["agent"], "desatranquia-tech-lead")
        for rule in ("Bash(git push *)", "Bash(rm *)", "Read(**/*.env)", "Edit(CONSTITUTION.md)"):
            self.assertIn(rule, settings["permissions"]["deny"])


class InstallScriptAgentsTest(unittest.TestCase):
    """E23d: install.sh passes the agent selection through, without a terminal and in its wizard."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="desatranquia-wizard-")
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.target = self.work / "project"
        self.target.mkdir()
        (self.target / "notes.txt").write_text("existing work")
        self.package = base.build_package(self.work / "dist")
        self.env = {"PATH": os.environ["PATH"], "HOME": str(self.work), "TMPDIR": str(self.work)}

    def installed_agents(self):
        return json.loads((self.target / STATE / "manifest.json").read_text())["agents"]

    def wizard(self, *answers, args=()):
        """Run install.sh on a real pseudo-terminal, typing each answer when its prompt appears."""
        command = ["sh", str(base.INSTALL_SH), "--package", str(self.package), *args]
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.target)
            os.execvpe(command[0], command, self.env)
        output, pending, deadline = b"", list(answers), time.monotonic() + 60
        while time.monotonic() < deadline:
            try:
                chunk = os.read(fd, 4096)
            except OSError:
                break
            if not chunk:
                break
            output += chunk
            if pending and output.rstrip().endswith((b":", b"]:")):
                os.write(fd, pending.pop(0).encode() + b"\n")
        os.close(fd)
        _, status = os.waitpid(pid, 0)
        return os.waitstatus_to_exitcode(status), output.decode(errors="replace")

    def test_non_interactive_selection_is_passed_through(self):
        subprocess.run(["sh", str(base.INSTALL_SH), "--package", str(self.package), "--target", str(self.target),
                        "--agents", "claude-code", "--yes"], env=self.env, check=True, capture_output=True,
                       stdin=subprocess.DEVNULL)
        self.assertEqual(self.installed_agents(), ["claude-code"])
        self.assertFalse((self.target / ".opencode").exists())
        result = subprocess.run(["sh", str(base.INSTALL_SH), "uninstall", "--package", str(self.package),
                                 "--target", str(self.target), "--agents", "all", "--yes"],
                                env=self.env, capture_output=True, stdin=subprocess.DEVNULL)
        self.assertEqual(result.returncode, 1)

    def test_wizard_previews_selects_both_agents_and_confirms(self):
        code, output = self.wizard("", "1,2", "y")
        self.assertEqual(code, 0, output)
        self.assertIn("Agents: OpenCode, Claude Code", output)
        self.assertLess(output.index("Install: CONSTITUTION.md"), output.index("Apply"))
        self.assertEqual(self.installed_agents(), ["opencode", "claude-code"])
        self.assertIn("rtk-ai/rtk", output)
        code, output = self.wizard("", "y", args=("uninstall",))
        self.assertEqual(code, 0, output)
        self.assertEqual(sorted(path.name for path in self.target.iterdir()), ["notes.txt"])

    def test_wizard_without_confirmation_writes_nothing(self):
        code, output = self.wizard("", "", "n")
        self.assertEqual(code, 2, output)
        self.assertIn("Agents: OpenCode", output)
        self.assertEqual(sorted(path.name for path in self.target.iterdir()), ["notes.txt"])


if __name__ == "__main__":
    unittest.main()
