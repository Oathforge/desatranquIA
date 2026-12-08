"""E23: exercise the public installer and its interrupted transaction recovery."""

import importlib.util
from contextlib import redirect_stdout
import hashlib
import io
from io import StringIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "install-local.py"
STATE = ".desatranquia-local"


def load_installer():
    spec = importlib.util.spec_from_file_location("installer", SCRIPT)
    installer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(installer)
    return installer


def interrupt_install(target, failure):
    """Run install-local.py in process and fail while publishing CONSTITUTION.md."""
    installer = load_installer()
    link = installer.os.link

    def fail_on_constitution(source, destination, **kwargs):
        if Path(destination) == target / "CONSTITUTION.md":
            raise failure
        return link(source, destination, **kwargs)

    with patch.object(installer.os, "link", side_effect=fail_on_constitution), redirect_stdout(StringIO()):
        try:
            installer.install(target, dry_run=False, yes=True)
        except type(failure):
            return
    raise AssertionError("the injected failure did not interrupt the installation")


class ProjectTestCase(unittest.TestCase):
    """A disposable project with user files that every installation must preserve."""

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


class InstallTest(ProjectTestCase):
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
        interrupt_install(self.target, failure)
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

    @unittest.skipUnless(shutil.which("opencode"), "OpenCode no disponible")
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


INSTALL_SH = ROOT / "install.sh"
BUILD = ROOT / "scripts" / "build-package.py"
RECOMMENDATIONS = ("rtk-ai/rtk", "colbymchenry/codegraph", "upstash/context7", "microsoft/playwright-mcp")


def pinned_version():
    return re.search(r'^DESATRANQUIA_VERSION="([^"]+)"$', INSTALL_SH.read_text(), re.M).group(1)


def build_package(output, version=None, source=ROOT, commit=None):
    version = version or pinned_version()
    command = [sys.executable, "-B", str(BUILD), "--version", version, "--output", str(output)]
    if commit:
        command += ["--commit", commit]
    if source != ROOT:
        command += ["--source", str(source)]
    subprocess.run(command, check=True, capture_output=True)
    return Path(output) / f"desatranquia-{version}.tar.gz"


def publish_release(repo, package, tag=None):
    """Lay out a package like a release asset: <repo>/releases/download/<tag>/<asset>."""
    tag = tag or pinned_version()
    folder = Path(repo) / "releases/download" / tag
    folder.mkdir(parents=True, exist_ok=True)
    for path in (package, Path(f"{package}.sha256")):
        shutil.copy(path, folder / path.name)
    return folder / package.name


class DistributableInstallerTest(ProjectTestCase):
    """E23c: install.sh downloads a pinned package, verifies it and delegates to install-local.py."""

    def setUp(self):
        super().setUp()
        self.work = self.target.parent
        self.tmp = self.work / "tmp"
        self.tmp.mkdir()
        self.package = build_package(self.work / "dist")
        self.repo = self.work / "repo"
        self.asset = publish_release(self.repo, self.package)

    def run_sh(self, *args, code=0, repo=None):
        env = {"PATH": os.environ["PATH"], "HOME": str(self.work), "TMPDIR": str(self.tmp),
               "DESATRANQUIA_REPO_URL": repo or f"file://{self.repo}"}
        result = subprocess.run(["sh", str(INSTALL_SH), *args], capture_output=True, text=True,
                                stdin=subprocess.DEVNULL, env=env, cwd=self.work, timeout=60)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, output)
        self.assertEqual(list(self.tmp.iterdir()), [], "install.sh left its working directory behind")
        return output

    def installed_source(self):
        return json.loads((self.target / STATE / "manifest.json").read_text())["source"]

    def test_package_holds_only_installation_files_and_is_reproducible(self):
        with tarfile.open(self.package) as bundle:
            names = {member.name.split("/", 1)[1] for member in bundle.getmembers()}
            manifest = bundle.extractfile(f"desatranquia-{pinned_version()}/MANIFEST.sha256").read().decode()
        self.assertEqual({line.split("  ")[1] for line in manifest.splitlines()} | {"MANIFEST.sha256"}, names)
        self.assertTrue(all(name.split("/")[0] in {"scripts", "profiles", "CONSTITUTION.md", "LICENSE",
                                                    "VERSION", "MANIFEST.sha256"} for name in names))
        self.assertNotIn("scripts/build-package.py", names)
        again = build_package(self.work / "again")
        self.assertEqual(again.read_bytes(), self.package.read_bytes())
        self.assertEqual((self.work / "dist/install.sh").read_bytes(), INSTALL_SH.read_bytes())

    def test_published_instructions_name_the_pinned_release(self):
        url = f"releases/download/{pinned_version()}/install.sh"
        for document in ("README.md", "README.es.md"):
            self.assertIn(url, (ROOT / document).read_text(), document)
        self.assertIn(url, INSTALL_SH.read_text())
        for document in ("CHANGELOG.md", "CHANGELOG.es.md"):
            self.assertIn(f"## {pinned_version()[1:]} ", (ROOT / document).read_text(), document)

    def test_build_refuses_a_version_other_than_the_pinned_one(self):
        result = subprocess.run([sys.executable, "-B", str(BUILD), "--version", "v9.9.9",
                                 "--output", str(self.work / "other")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("install.sh", result.stderr)

    def test_release_dry_run_install_repeat_and_uninstall(self):
        output = self.run_sh("--target", str(self.target), "--dry-run")
        for expected in (pinned_version(), str(self.target), "CONSTITUTION.md", "Package verified"):
            self.assertIn(expected, output)
        self.assertFalse(any(link in output for link in RECOMMENDATIONS))
        self.assertEqual(self.snapshot(), self.baseline)
        self.run_sh("--target", str(self.target), code=2)
        self.assertEqual(self.snapshot(), self.baseline)
        output = self.run_sh("--target", str(self.target), "--yes")
        self.assertTrue(all(link in output for link in RECOMMENDATIONS))
        self.assertIn("none has been installed", output)
        self.assertRegex(self.installed_source(), rf"^desatranquIA {re.escape(pinned_version())}(@[0-9a-f]{{40}})?$")
        installed = self.snapshot()
        self.assertIn("intact", self.run_sh("--target", str(self.target), "--yes"))
        self.assertEqual(self.snapshot(), installed)
        self.assertIn(pinned_version(), self.run_sh("uninstall", "--target", str(self.target), "--yes"))
        self.assertEqual(self.snapshot(), self.baseline)

    def test_corrupt_or_tampered_downloads_write_nothing(self):
        original = self.asset.read_bytes()
        self.asset.write_bytes(original[:-10])
        self.assertIn("SHA-256", self.run_sh("--target", str(self.target), "--yes", code=1))
        # A consistent outer checksum does not hide a file that disagrees with the manifest.
        with tarfile.open(self.package) as source, tarfile.open(self.asset, "w:gz") as copy:
            for member in source.getmembers():
                data = source.extractfile(member).read()
                if member.name.endswith("/CONSTITUTION.md"):
                    data += b"\nInjected rule.\n"
                    member.size = len(data)
                copy.addfile(member, io.BytesIO(data))
        Path(f"{self.asset}.sha256").write_text(
            f"{hashlib.sha256(self.asset.read_bytes()).hexdigest()}  {self.asset.name}\n")
        self.assertIn("manifest", self.run_sh("--target", str(self.target), "--yes", code=1))
        self.assertEqual(self.snapshot(), self.baseline)

    def test_wrong_version_missing_checksum_and_missing_release_are_rejected(self):
        other = build_package(self.work / "main", version="main", commit="0" * 40)
        self.asset.write_bytes(other.read_bytes())  # a main package served under the pinned tag
        Path(f"{self.asset}.sha256").write_text(
            f"{hashlib.sha256(self.asset.read_bytes()).hexdigest()}  {self.asset.name}\n")
        self.assertIn("unexpected version", self.run_sh("--target", str(self.target), "--yes", code=1))
        lone = self.work / "lone.tar.gz"
        shutil.copy(self.package, lone)
        self.assertIn(".sha256", self.run_sh("--package", str(lone), "--target", str(self.target), "--yes", code=1))
        self.run_sh("--version", "v0.0.1", "--target", str(self.target), "--yes", code=1)
        self.assertEqual(self.snapshot(), self.baseline)

    def test_local_package_installs_and_records_its_origin(self):
        self.run_sh("--package", str(self.package), "--target", str(self.target), "--agents", "opencode", "--yes")
        self.assertRegex(self.installed_source(), rf"^desatranquIA {re.escape(pinned_version())}(@[0-9a-f]{{40}})?$")
        self.run_sh("uninstall", "--package", str(self.package), "--target", str(self.target), "--yes")
        self.assertEqual(self.snapshot(), self.baseline)

    def test_main_channel_resolves_and_records_a_single_commit(self):
        upstream = self.work / "upstream"
        shutil.copytree(ROOT, upstream, ignore=shutil.ignore_patterns(".git", ".local", ".codegraph", "__pycache__"))

        def git(*args):
            return subprocess.check_output(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                            *args], cwd=upstream, text=True).strip()

        git("init", "-q", "-b", "main")
        git("add", "-A")
        git("commit", "-q", "-m", "synthetic main")
        commit = git("rev-parse", "HEAD")
        output = self.run_sh("--channel", "main", "--target", str(self.target), "--yes", repo=str(upstream))
        self.assertIn(commit, output)
        self.assertEqual(self.installed_source(), f"desatranquIA main@{commit}")
        self.run_sh("uninstall", "--commit", commit, "--target", str(self.target), "--yes", repo=str(upstream))
        self.assertEqual(self.snapshot(), self.baseline)
        self.run_sh("--channel", "beta", "--target", str(self.target), "--yes", code=1)
        self.run_sh("--commit", "abc", "--target", str(self.target), "--yes", code=1)

    def test_existing_configuration_and_unsafe_invocations_change_nothing(self):
        self.write("opencode.jsonc", "{}")
        before = self.snapshot()
        self.assertIn("opencode.jsonc", self.run_sh("--target", str(self.target), "--yes", code=1))
        self.assertIn("--target", self.run_sh("--yes", code=1))
        self.run_sh("--target", str(self.target), "--dry-run", "--yes", code=1)
        self.run_sh("--version", "v1.0.0", "--channel", "main", "--target", str(self.target), "--yes", code=1)
        self.run_sh("--target", str(self.work), "--yes", code=1)  # HOME is never a project root
        self.assertEqual(self.snapshot(), before)

    def test_interrupted_install_through_install_sh_can_be_retired(self):
        interrupt_install(self.target, KeyboardInterrupt())
        self.run_sh("--target", str(self.target), "--yes", code=1)
        self.run_sh("uninstall", "--target", str(self.target), "--yes")
        self.assertEqual(self.snapshot(), self.baseline)

    @unittest.skipUnless(shutil.which("opencode"), "OpenCode no disponible")
    def test_runtime_loads_the_profile_installed_by_install_sh(self):
        sandbox = self.work / "runtime"
        env = {"PATH": os.environ["PATH"], "HOME": str(sandbox),
               **{f"XDG_{key}_HOME": str(sandbox / key.lower()) for key in ("CONFIG", "DATA", "CACHE", "STATE")}}
        subprocess.run(["git", "init", "-q"], cwd=self.target, env=env, check=True)
        self.run_sh("--target", str(self.target), "--yes")
        agents = json.loads(subprocess.check_output(["opencode", "debug", "agents", "--standalone"],
                                                    cwd=self.target, env=env, timeout=20))
        self.assertEqual(len([agent for agent in agents if agent["id"].startswith("desatranquia-")]), 7)


if __name__ == "__main__":
    unittest.main()
