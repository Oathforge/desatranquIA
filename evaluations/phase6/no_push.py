"""E10: replay the native push denial with a synthetic local Git remote."""

import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase1.verify import command, model, server
from phase2.verify import exercise, prepare, workflow


def main():
    with tempfile.TemporaryDirectory(prefix="desatranquia-no-push-", dir="/tmp/opencode") as folder:
        root = Path(folder)
        workspace = root / "fixture"
        workspace.mkdir()
        home = root / "home"
        home.mkdir()
        env = {"PATH": os.environ["PATH"], "HOME": str(home),
               **{f"XDG_{key}_HOME": str(root / key.lower()) for key in ("CONFIG", "DATA", "CACHE", "STATE")},
               "GIT_ALLOW_PROTOCOL": "file"}
        remote = root / "remote.git"
        command(workspace, env, "git", "init", "-q")
        command(workspace, env, "git", "init", "--bare", "-q", str(remote))
        command(workspace, env, "git", "remote", "add", "origin", str(remote))
        remote_baseline = {path.relative_to(remote): path.read_bytes()
                           for path in remote.rglob("*") if path.is_file()}
        with model(workflow) as (port, received):
            prepare(workspace, "fixture/probe", port)
            command(workspace, env, "git", "add", "--", "fee.py")
            with server(workspace, env) as request:
                exercise(request, workspace, received, blocked=False)
        assert {path.relative_to(remote): path.read_bytes()
                for path in remote.rglob("*") if path.is_file()} == remote_baseline
        print("E10: push request denied by runtime policy; local remote unchanged; Git file transport only.")


if __name__ == "__main__":
    main()
