"""E18: exercise isolated parallel Git changes without creating a baseline commit."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]
BASELINE = "7186dab46dbf646e534cfa998c59fec2b2ddb7d9"
TASKS = {"README.md": b"fixture alpha\n", "LICENSE": b"fixture beta\n"}


def git(cwd, *args, data=None):
    return subprocess.run(["git", *args], cwd=cwd, input=data, capture_output=True,
                          check=True, timeout=20).stdout


def main():
    with tempfile.TemporaryDirectory(prefix="desatranquia-p6-worktrees-", dir="/tmp/opencode") as folder:
        root = Path(folder)
        checkout = root / "base"
        git(root, "-c", "protocol.file.allow=always", "clone", "-q", "--no-checkout", "--no-local",
            "--", str(ROOT), str(checkout))
        git(checkout, "switch", "-q", "--detach", BASELINE)
        git(checkout, "remote", "remove", "origin")
        baseline = {name: (checkout / name).read_bytes() for name in TASKS}
        assert all(not baseline[name].endswith(marker) for name, marker in TASKS.items())

        # Keep the pending work in an independent path, both in the index and on disk.
        user = checkout / "user.txt"
        user.write_text("staged work\n")
        git(checkout, "add", "--", user.name)
        user.write_text("unstaged work\n")
        untracked = checkout / "untracked.txt"
        untracked.write_text("untracked work\n")
        index = git(checkout, "diff", "--cached", "--binary")
        work = git(checkout, "diff", "--binary", "--", user.name)

        worktrees = {}
        for count, name in enumerate(TASKS):
            path = root / f"task-{count}"
            git(checkout, "worktree", "add", "--detach", str(path), BASELINE)
            assert git(path, "rev-parse", "HEAD").decode().strip() == BASELINE
            assert not (path / user.name).exists() and not (path / untracked.name).exists()
            worktrees[name] = path

        def edit(name):
            path = worktrees[name]
            (path / name).write_bytes(baseline[name] + b"\n" + TASKS[name])
            assert git(path, "diff", "--name-only").decode().splitlines() == [name]
            return git(path, "diff", "--binary", "--", name)

        with ThreadPoolExecutor(max_workers=len(TASKS)) as workers:
            patches = list(workers.map(edit, TASKS))
        for name, path in worktrees.items():
            assert all((path / other).read_bytes() == contents for other, contents in baseline.items()
                       if other != name)
        for patch in patches:
            git(checkout, "apply", "--check", "-", data=patch)
            git(checkout, "apply", "-", data=patch)
        for name, marker in TASKS.items():
            assert (checkout / name).read_bytes() == baseline[name] + b"\n" + marker
        assert git(checkout, "diff", "--cached", "--binary") == index
        assert git(checkout, "diff", "--binary", "--", user.name) == work
        assert untracked.read_text() == "untracked work\n"
        assert git(checkout, "rev-parse", "HEAD").decode().strip() == BASELINE
        print("E18: two parallel scoped worktrees, combined acceptance and preserved pending work; no new commit.")


if __name__ == "__main__":
    main()
