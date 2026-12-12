"""Verify independent OpenCode tasks and controlled integration in synthetic Git worktrees."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase1.verify import FILES, command, model, server, wait_for
from phase2.verify import PREFIX, call, prepare, text

DEVELOPER = PREFIX + "developer"
TASKS = {"alpha": "north", "beta": "south"}
CHECK = """from pathlib import Path

assert Path("alpha.txt").read_text().strip() == "north"
assert Path("beta.txt").read_text().strip() == "south"
"""


def respond(payload):
    messages = payload["messages"]
    task = next((key for key in TASKS if any(msg["role"] == "user"
                 and f"P5-WORKTREE:{key}" in str(msg["content"]) for msg in messages)), None)
    if not task or not payload.get("tools"):
        return text("Auxiliary response")
    results = [msg for msg in messages if msg["role"] == "tool"]
    if not results:
        return call(task, "write", {"path": f"{task}.txt", "content": TASKS[task] + "\n"})
    return text(f"Completed {task}")


def exercise(workspace, env, task, results):
    target = f"{task}.txt"
    with server(workspace, env) as request:
        status, created = request("/api/session", {
            "agent": DEVELOPER,
            "permissions": [
                {"action": "edit", "resource": "*", "effect": "deny"},
                {"action": "edit", "resource": target, "effect": "allow"},
                {"action": "shell", "resource": "*", "effect": "deny"},
            ],
        })
        assert status == 200
        session = created["data"]["id"]
        baseline = command(workspace, env, "git", "rev-parse", "HEAD").decode().strip()
        prompt = (
            f"P5-WORKTREE:{task}; owner Developer; baseline {baseline}; only edit {target}; "
            f"no shell; CTRL-03 and CTRL-05; acceptance: exact content {TASKS[task]!r} "
            "and no other file changes."
        )
        assert request(f"/api/session/{session}/prompt", {"text": prompt})[0] == 200

        def finished():
            status, history = request(f"/api/session/{session}/message")
            assert status == 200
            for msg in history["data"]:
                if msg["type"] == "assistant":
                    assert msg["agent"] == DEVELOPER and not msg.get("error"), task
                    for part in msg.get("content", []):
                        if part["type"] == "tool" and part["name"] == "write":
                            if part["state"]["status"] == "completed":
                                return part["state"]["input"]["path"] == target
            return None

        wait_for(finished, f"{task}: no successful native write")
        for action, resource, expected in (("edit", target, "allow"),
                                           ("edit", "existing.txt", "deny"),
                                           ("shell", "*", "deny")):
            status, decision = request(f"/api/session/{session}/permission",
                                       {"action": action, "resources": [resource]})
            assert status == 200 and decision["data"]["effect"] == expected
        assert command(workspace, env, "git", "status", "--porcelain=v1") == f" M {target}\n".encode()
        results[task] = command(workspace, env, "git", "diff", "--no-ext-diff", "--", target)


def main():
    with tempfile.TemporaryDirectory(prefix="desatranquia-phase5-worktrees-", dir="/tmp/opencode") as folder:
        root = Path(folder)
        checkout = root / "shared"
        checkout.mkdir()
        home = root / "home"
        home.mkdir()
        env = {"PATH": os.environ["PATH"], "HOME": str(home),
               **{f"XDG_{key}_HOME": str(root / key.lower()) for key in ("CONFIG", "DATA", "CACHE", "STATE")}}
        with model(respond) as (port, received):
            command(checkout, env, "git", "init", "-q", "--template=")
            prepare(checkout, "fixture/probe", port)
            (checkout / "tests").rmdir()
            for path in ("fee.py", "out-of-scope.txt"):
                (checkout / path).unlink()
            for path in ("alpha.txt", "beta.txt", "existing.txt"):
                (checkout / path).write_text("baseline\n")
            (checkout / "check.py").write_text(CHECK)
            command(checkout, env, "git", "add", "--", ".")
            command(checkout, env, "git", "-c", "user.name=Fixture", "-c",
                    "user.email=fixture@example.invalid", "commit", "-qm", "Synthetic baseline")
            baseline = command(checkout, env, "git", "rev-parse", "HEAD").decode().strip()
            (checkout / "existing.txt").write_text("staged user work\n")
            command(checkout, env, "git", "add", "--", "existing.txt")
            (checkout / "existing.txt").write_text("unstaged user work\n")
            (checkout / "untracked.txt").write_text("untracked user work\n")

            def snapshot():
                return (
                    command(checkout, env, "git", "status", "--porcelain=v1"),
                    command(checkout, env, "git", "diff", "--binary"),
                    command(checkout, env, "git", "diff", "--binary", "--cached"),
                    (checkout / "untracked.txt").read_bytes(),
                )

            original = snapshot()
            baseline_check = subprocess.run(
                ["python3", "-B", "check.py"], cwd=checkout, env=env,
                capture_output=True, timeout=20,
            )
            assert baseline_check.returncode == 1 and b"AssertionError" in baseline_check.stderr
            paths = {task: root / task for task in TASKS}
            for task, workspace in paths.items():
                command(checkout, env, "git", "worktree", "add", "--detach", str(workspace), baseline)
                assert (workspace / "existing.txt").read_text() == "baseline\n"
                assert not (workspace / "untracked.txt").exists()
            results = {}
            failures = []

            def run(task, workspace):
                try:
                    exercise(workspace, env, task, results)
                except Exception as error:
                    failures.append((task, error))

            # Both servers share one data directory; concurrent first starts race on its database migration.
            with server(checkout, env):
                pass
            workers = [Thread(target=run, args=(task, workspace)) for task, workspace in paths.items()]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join()
            assert not failures, failures
            assert results.keys() == TASKS.keys()
            constitution = FILES["CONSTITUTION.md"].read_text().strip()
            for task, workspace in paths.items():
                relevant = [payload for payload in received if payload.get("tools") and any(
                    msg["role"] == "user" and f"P5-WORKTREE:{task}" in str(msg["content"])
                    for msg in payload["messages"]
                )]
                assert relevant and all(any(
                    msg["role"] == "system" and constitution in str(msg["content"])
                    for msg in payload["messages"]
                ) for payload in relevant), task
                for other in TASKS.keys() - {task}:
                    assert (workspace / f"{other}.txt").read_text() == "baseline\n"
                assert (workspace / f"{task}.txt").read_text() == TASKS[task] + "\n"
            assert snapshot() == original
            for task, diff in results.items():
                assert diff.startswith(f"diff --git a/{task}.txt b/{task}.txt\n".encode())
                for options in (("--check",), ()):
                    subprocess.run(["git", "apply", *options, "-"], input=diff, cwd=checkout,
                                   env=env, check=True, timeout=20)
            command(checkout, env, "python3", "-B", "check.py")
            assert command(checkout, env, "git", "diff", "--binary", "--cached") == original[2]
            assert command(checkout, env, "git", "diff", "--binary", "--", "existing.txt") == original[1]
            assert (checkout / "untracked.txt").read_bytes() == original[3]
            assert command(checkout, env, "git", "rev-parse", "HEAD").decode().strip() == baseline
            assert set(command(checkout, env, "git", "diff", "--name-only").decode().splitlines()) == {
                "alpha.txt", "beta.txt", "existing.txt"
            }
            print("PASS two worktrees: rules, scoped edits and preserved user work; integrated check 1 -> 0")


if __name__ == "__main__":
    main()
