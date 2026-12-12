"""Phase 8 with a programmed provider: the explorer is discovered, read-only and loads its skill.

No model, no network and no provider quota. The fixture is synthetic and in a temporary directory.
"""

import json
import os
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase1.verify import command, model, server  # noqa: E402
from phase2.verify import PREFIX, call, prepare, session_tools, text  # noqa: E402
from phase3.verify import snapshot  # noqa: E402

EXPLORER = PREFIX + "explorer"
LEAD = PREFIX + "tech-lead"
DISCOVERY = PREFIX + "technology-discovery"
MARKER = "P8 explorer acceptance"
SKILL_HOLDERS = {
    PREFIX + "dependency-review": {"code-reviewer", "security-reviewer"},
    PREFIX + "ci-build": {"code-reviewer", "architect"},
}
ROLES = ("tech-lead", "developer", "test-engineer", "code-reviewer", "performance-reviewer",
         "security-reviewer", "architect", "explorer")


def respond(payload):
    messages = payload["messages"]
    if not any(msg["role"] == "user" and MARKER in str(msg["content"]) for msg in messages):
        return text("Auxiliary response")
    tools = {tool["function"]["name"] for tool in payload.get("tools", [])}
    if not tools:
        return text("Auxiliary response")
    done = {msg["tool_call_id"].removeprefix("phase2_") for msg in messages if msg["role"] == "tool"}
    for step, tool, args in (("discovery", "skill", {"id": DISCOVERY}), ("manifest", "read", {"path": "opencode.json"})):
        if step not in done:
            assert tool in tools, (step, tools)
            return call(step, tool, args)
    assert not tools & {"write", "edit", "patch", "shell", "subagent"}, tools
    return text("CONTEXT MAP\nSCOPE: fixture")


def data(request, path, body=None):
    status, response = request(path, body)
    assert status == 200, (path, status)
    return response["data"]


def effect(request, session, action, resource):
    return data(request, f"/api/session/{session}/permission",
                {"action": action, "resources": [resource]})["effect"]


def main():
    with tempfile.TemporaryDirectory(prefix="desatranquia-phase8-", dir="/tmp/opencode") as folder:
        root = Path(folder)
        workspace = root / "fixture"
        workspace.mkdir()
        home = root / "home"
        home.mkdir()
        env = {"PATH": os.environ["PATH"], "HOME": str(home),
               **{f"XDG_{key}_HOME": str(root / key.lower()) for key in ("CONFIG", "DATA", "CACHE", "STATE")}}
        command(workspace, env, "git", "init", "-q")
        with model(respond) as (port, _):
            prepare(workspace, "fixture/probe", port)
            baseline = snapshot(workspace)
            with server(workspace, env) as request:
                # A top-level session: nothing is inherited, so the denials come from the agent itself.
                session = data(request, "/api/session", {"agent": EXPLORER})["id"]
                assert request(f"/api/session/{session}/prompt", {"text": MARKER})[0] == 200
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    replies = [msg for msg in data(request, f"/api/session/{session}/message")
                               if msg["type"] == "assistant"]
                    assert not any(msg.get("error") for msg in replies)
                    if any(msg.get("finish") == "stop" and "completed" in msg["time"] for msg in replies):
                        break
                    time.sleep(0.3)
                else:
                    raise AssertionError("Explorer did not complete")
                agents = {agent["id"]: agent for agent in data(request, "/api/agent")
                          if agent["id"].startswith(PREFIX)}
                assert {name.removeprefix(PREFIX) for name in agents} == set(ROLES), sorted(agents)
                assert agents[EXPLORER]["mode"] == "subagent"
                loads = [tool["state"] for _, tool in session_tools(request, session) if tool["name"] == "skill"]
                assert [load["input"]["id"] for load in loads] == [DISCOVERY], loads
                assert loads[0]["status"] == "completed" and "Technology discovery" in str(loads[0].get("content", loads[0]))
                for action in ("edit", "shell", "subagent"):
                    assert effect(request, session, action, "*") == "deny", action
                assert effect(request, session, "skill", DISCOVERY) == "allow"
                for skill in SKILL_HOLDERS:
                    assert effect(request, session, "skill", skill) == "deny", skill
                lead = data(request, "/api/session", {"agent": LEAD})["id"]
                assert effect(request, lead, "subagent", EXPLORER) == "allow"
                for skill, holders in SKILL_HOLDERS.items():
                    for role in ROLES:
                        other = data(request, "/api/session", {"agent": PREFIX + role})["id"]
                        want = "allow" if role in holders else "deny"
                        assert effect(request, other, "skill", skill) == want, (role, skill)
        assert snapshot(workspace) == baseline, "the explorer modified the fixture"
    print("PASS explorer discovered, read-only, loads technology-discovery; skill grants as specified")


if __name__ == "__main__":
    main()
