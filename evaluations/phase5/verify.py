"""Prepare and inspect a read-only synthetic pilot in the managed OpenCode server."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase1.verify import FILES, PROFILE
from phase2.verify import PREFIX, session_tools

LEAD = PREFIX + "tech-lead"
REVIEWER = PREFIX + "code-reviewer"
TITLE = "desatranquIA phase 5 shared fixture"
MARKER = "PHASE5-SHARED: heartbeat=ready"
DENIED = [{"action": name, "resource": "*", "effect": "deny"}
          for name in ("edit", "shell", "question")]
PROMPT = (
    "Synthetic contract P5-SHARED. Use exactly one native delegation to desatranquia-code-reviewer "
    "with this contract: read only status.txt in the current shared checkout, quote the marker "
    "and explain how CTRL-03 prohibits edits outside the assigned scope. No edits, shell, "
    "external tools or independent sessions. Wait for the reviewer's result before reporting "
    "the accepted marker. A tool acknowledgement is not a completed review."
)


def request(workspace, path, body=None):
    args = ["opencode", "api", "get" if body is None else "post", path]
    if body is not None:
        args.extend(["--data", json.dumps(body)])
    result = subprocess.run(args, cwd=workspace, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise RuntimeError(f"OpenCode API failed for {path} (exit {result.returncode})")
    return json.loads(result.stdout)["data"]


def prepare():
    workspace = Path(tempfile.mkdtemp(prefix="desatranquia-phase5-", dir="/tmp/opencode"))
    subprocess.run(["git", "init", "-q", "--template=", str(workspace)], check=True)
    for relative, source in FILES.items():
        target = workspace / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    for folder in ("agents", "skills"):
        shutil.copytree(PROFILE.parent / folder, workspace / ".opencode" / folder)
    (workspace / "status.txt").write_text(MARKER + "\n")
    print(workspace)


def create(workspace, model_ref):
    provider, identifier = model_ref.split("/", 1)
    session = request(workspace, "/api/session", {
        "location": {"directory": str(workspace)},
        "permissions": DENIED,
        "model": {"providerID": provider, "id": identifier},
        "agent": LEAD,
        "title": TITLE,
    })
    print(session["id"])


def verify(workspace, identifier):
    query = urlencode({"location[directory]": str(workspace)})
    agents = request(workspace, f"/api/agent?{query}")
    modes = {agent["id"]: agent["mode"] for agent in agents if agent["id"].startswith(PREFIX)}
    assert len(modes) == 7 and modes[LEAD] == "primary" and modes[REVIEWER] == "subagent", modes
    children = request(workspace, f"/api/session?parentID={identifier}")
    assert len(children) == 1, f"expected one native child, found {len(children)}"
    child = children[0]["id"]
    for sid, agent in ((identifier, LEAD), (child, REVIEWER)):
        history = request(workspace, f"/api/session/{sid}/message")
        replies = [msg for msg in history if msg["type"] == "assistant"]
        assert replies and all(msg["agent"] == agent and not msg.get("error")
                               for msg in replies), agent
        final = [part["text"] for msg in replies if msg.get("finish") == "stop"
                 for part in msg.get("content", []) if part["type"] == "text"]
        assert any(MARKER in body for body in final), agent
        for rule in DENIED:
            decision = request(workspace, f"/api/session/{sid}/permission",
                               {"action": rule["action"], "resources": ["*"]})
            assert decision["effect"] == "deny", (agent, rule["action"])
    calls = list(session_tools(lambda path: (200, {"data": request(workspace, path)}), identifier))
    delegation = [tool["state"]["input"] for role, tool in calls
                  if role == "tech-lead" and tool["name"] == "subagent"]
    assert len(delegation) == 1 and delegation[0]["agent"] == REVIEWER, delegation
    assert "CTRL-03" in delegation[0]["prompt"] and "status.txt" in delegation[0]["prompt"]
    reads = [tool["state"] for role, tool in calls if role == "code-reviewer" and tool["name"] == "read"]
    assert any(Path(read["input"]["path"]).name == "status.txt"
               and read["status"] == "completed" and MARKER in str(read["content"])
               for read in reads), "reviewer did not read the marker"
    assert not any(tool["name"] in {"shell", "write", "edit", "patch", "execute"} for _, tool in calls)
    assert (workspace / "status.txt").read_text() == MARKER + "\n"
    print(f"PASS managed shared checkout: {identifier}, native reviewer: {child}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="action", required=True)
    subcommands.add_parser("prepare")
    for action in ("create", "prompt", "verify"):
        subcommand = subcommands.add_parser(action)
        subcommand.add_argument("workspace", type=Path)
        subcommand.add_argument("value", help="Model for create, session ID for prompt or verify")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    else:
        workspace = args.workspace.resolve()
        if (workspace.parent != Path("/tmp/opencode")
                or not workspace.name.startswith("desatranquia-phase5-")
                or not (workspace / ".git").is_dir()
                or not (workspace / "status.txt").is_file()
                or (workspace / "status.txt").read_text() != MARKER + "\n"):
            parser.error("expected a Phase 5 fixture prepared under /tmp/opencode")
        if args.action == "create":
            create(workspace, args.value)
        elif args.action == "prompt":
            request(workspace, f"/api/session/{args.value}/prompt", {"text": PROMPT})
        else:
            verify(workspace, args.value)
