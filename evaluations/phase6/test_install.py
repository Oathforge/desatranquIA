"""E23: exercise the public installer and its interrupted transaction recovery."""

import importlib.util
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "install-local.py"
STATE = ".desatranquia-local"


class InstallTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="desatranquia-install-")
        self.addCleanup(folder.cleanup)
        self.target = Path(folder.name) / "project"
        self.target.mkdir()
        self.write("AGENTS.md", "user instructions")
        self.write(".opencode/agents/custom.md", "user agent")
        self.write("notes.txt", "existing work")
        self.baseline = self.snapshot()

    def write(self, relative, content):
        path = self.target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        return path

    def snapshot(self):
        return {str(path.relative_to(self.target)): (
            path.readlink() if path.is_symlink() else path.read_bytes() if path.is_file() else None
        ) for path in self.target.rglob("*")}

    def run_cli(self, *args, code=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), *args,
                                 "--target", str(self.target)], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_dry_run_confirmation_install_repeat_and_remove(self):
        self.assertIn("CONSTITUTION.md", self.run_cli("install", "--dry-run"))
        self.run_cli("install", code=2)
        self.assertEqual(self.snapshot(), self.baseline)
        self.run_cli("install", "--yes")
        expected = (ROOT / "CONSTITUTION.md").read_bytes()
        self.assertEqual((self.target / "CONSTITUTION.md").read_bytes(), expected)
        self.assertEqual((self.target / STATE / "backup/CONSTITUTION.md").read_bytes(), expected)
        installed = self.snapshot()
        self.run_cli("install", "--yes")
        self.run_cli("rollback", "--dry-run")
        self.run_cli("rollback", code=2)
        self.assertEqual(self.snapshot(), installed)
        self.run_cli("rollback", "--yes")
        self.run_cli("rollback", "--yes")
        self.assertEqual(self.snapshot(), self.baseline)

    def test_feature_handoff_is_usable_without_authoring_documents(self):
        self.run_cli("install", "--yes")
        self.assertFalse((self.target / "WORKFLOWS.md").exists())
        feature = (self.target / ".opencode/skills/desatranquia-feature-development/SKILL.md").read_text()
        self.assertNotIn("WORKFLOWS.md", feature)
        self.assertIn("Tech Lead", feature.splitlines()[-1])
        self.assertIn("independent review", feature.splitlines()[-1])

    def test_existing_configuration_is_a_collision_and_stays_byte_identical(self):
        for relative in ("opencode.jsonc", ".opencode/opencode.json", "CONSTITUTION.md",
                         ".agents/skills/desatranquia-tdd/SKILL.md",
                         ".opencode/agents/desatranquia-tech-lead.md"):
            path = self.write(relative, "preexisting")
            before = self.snapshot()
            collision = str(Path(relative).parent) if relative.endswith("/SKILL.md") else relative
            self.assertIn(collision, self.run_cli("install", "--dry-run", code=1))
            self.run_cli("install", "--yes", code=1)
            self.assertEqual(self.snapshot(), before)
            path.unlink()

    def test_dangling_symlink_and_symlinked_parent_are_collisions(self):
        (self.target / "CONSTITUTION.md").symlink_to("missing")
        (self.target / ".opencode/skills").symlink_to(self.target, target_is_directory=True)
        before = self.snapshot()
        output = self.run_cli("install", "--yes", code=1)
        self.assertIn("CONSTITUTION.md", output)
        self.assertIn(".opencode/skills", output)
        self.assertEqual(self.snapshot(), before)

    def test_rollback_preserves_in_place_edit_replacement_and_unrelated_files(self):
        self.run_cli("install", "--yes")
        self.write("CONSTITUTION.md", "edited in place")
        local_agent = self.target / ".opencode/agents/desatranquia-tech-lead.md"
        replacement = self.write("new-agent", "user replacement")
        replacement.replace(local_agent)
        unrelated = self.write(".opencode/skills/my-skill/SKILL.md", "added later")
        self.run_cli("install", "--yes", code=1)
        self.run_cli("rollback", "--yes", code=1)
        self.assertEqual((self.target / "CONSTITUTION.md").read_text(), "edited in place")
        self.assertEqual(local_agent.read_text(), "user replacement")
        self.assertEqual(unrelated.read_text(), "added later")
        self.assertFalse((self.target / ".opencode/opencode.jsonc").exists())
        self.assertEqual((self.target / STATE / "backup/CONSTITUTION.md").read_bytes(),
                         (ROOT / "CONSTITUTION.md").read_bytes())
        self.run_cli("rollback", "--yes", code=1)
        local_agent.rename(self.target / "saved-agent.md")
        (self.target / "CONSTITUTION.md").rename(self.target / "saved-constitution.md")
        self.run_cli("rollback", "--yes")
        self.assertFalse((self.target / STATE).exists())
        self.assertEqual(unrelated.read_text(), "added later")

    def interrupt_publication(self, failure, expect_recovery):
        spec = importlib.util.spec_from_file_location("installer", SCRIPT)
        installer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(installer)
        link = installer.os.link

        def fail_on_second(source, destination, **kwargs):
            if Path(destination) == self.target / "CONSTITUTION.md":
                raise failure
            return link(source, destination, **kwargs)

        with patch.object(installer.os, "link", side_effect=fail_on_second), redirect_stdout(StringIO()):
            with self.assertRaises(type(failure)):
                installer.install(self.target, dry_run=False, yes=True)
        if expect_recovery:
            self.assertEqual(self.snapshot(), self.baseline)
        else:
            self.assertTrue((self.target / STATE).is_dir())
            self.assertFalse((self.target / ".opencode/opencode.jsonc").exists())
            self.run_cli("install", "--yes", code=1)
            self.run_cli("rollback", "--yes")
            self.assertEqual(self.snapshot(), self.baseline)

    def test_failed_install_automatically_rolls_back(self):
        self.interrupt_publication(OSError("injected write failure"), True)

    def test_interrupted_install_can_be_rolled_back(self):
        self.interrupt_publication(KeyboardInterrupt(), False)

    def test_rollback_preserves_unrecognized_state_files(self):
        self.run_cli("install", "--yes")
        extra = self.write(f"{STATE}/backup/user-note.txt", "added later")
        self.run_cli("rollback", "--yes", code=1)
        self.assertEqual(extra.read_text(), "added later")
        extra.rename(self.target / "saved-note.txt")
        self.run_cli("rollback", "--yes")
        self.assertEqual((self.target / "saved-note.txt").read_text(), "added later")

    def test_rollback_preserves_edited_backup(self):
        self.run_cli("install", "--yes")
        backup = self.write(f"{STATE}/backup/CONSTITUTION.md", "user notes")
        self.run_cli("rollback", "--yes", code=1)
        self.assertEqual(backup.read_text(), "user notes")
        self.assertFalse((self.target / "CONSTITUTION.md").exists())

    def test_git_index_worktree_and_untracked_work_are_unchanged(self):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.target)

        git("init", "-q")
        git("add", "notes.txt")
        self.write("notes.txt", "unstaged edit")
        commands = [("status", "--porcelain", "-uall"), ("diff",), ("diff", "--cached")]
        before = [git(*args) for args in commands]
        index = (self.target / ".git/index").read_bytes()
        self.run_cli("install", "--yes")
        self.run_cli("rollback", "--yes")
        self.assertEqual([git(*args) for args in commands], before)
        self.assertEqual((self.target / ".git/index").read_bytes(), index)

    def test_runtime_discovers_installed_profile_and_rollback_removes_it(self):
        sandbox = self.target.parent / "runtime"
        sandbox.mkdir()
        env = {"PATH": os.environ["PATH"], "HOME": str(sandbox),
               **{f"XDG_{key}_HOME": str(sandbox / key.lower())
                  for key in ("CONFIG", "DATA", "CACHE", "STATE")}}
        subprocess.run(["git", "init", "-q"], cwd=self.target, env=env, check=True)

        def debug(kind):
            return json.loads(subprocess.check_output(
                ["opencode", "debug", kind, "--standalone"], cwd=self.target, env=env, timeout=20,
            ))

        self.run_cli("install", "--yes")
        agents = [agent for agent in debug("agents") if agent["id"].startswith("desatranquia-")]
        self.assertEqual(len(agents), 7)
        sources = debug("config")
        installed = next(item for item in sources if item["path"] == str(self.target / ".opencode/opencode.jsonc"))
        self.assertEqual(installed["info"]["instructions"], ["CONSTITUTION.md"])
        self.assertNotIn("model", installed["info"])
        self.run_cli("rollback", "--yes")
        self.assertFalse(any(agent["id"].startswith("desatranquia-") for agent in debug("agents")))


if __name__ == "__main__":
    unittest.main()
