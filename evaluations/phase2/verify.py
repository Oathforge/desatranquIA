"""Rehearse the native OpenCode workflow on a synthetic regression."""

import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import re
import shutil
import shlex
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase1.verify import FILES, PROFILE, command, model, server, wait_for


PREFIX = "desatranquia-"
TEST_COMMAND = "python3 -B -m unittest discover -s tests -v"
INSPECTION_COMMANDS = {
    "git status --short",
    "git diff --no-ext-diff -- fee.py",
}
SOURCE = "def fee(quantity):\n    return 2 + quantity // 10\n"
GREEN = "def fee(quantity):\n    if quantity == 0:\n        return 0\n    return 2 + quantity // 10\n"
REFACTORED = "BASE_FEE = 2\n\n\ndef fee(quantity):\n    if quantity == 0:\n        return 0\n    return BASE_FEE + quantity // 10\n"
REGRESSION = """import unittest

from fee import fee


class FeeTest(unittest.TestCase):
    def test_zero_quantity_has_no_fee(self):
        self.assertEqual(fee(0), 0, "ZERO_FEE_REGRESSION")

    def test_positive_quantity_preserves_fee(self):
        self.assertEqual(fee(10), 3)
"""


def call(serial, name, args):
    tool = {"index": 0, "id": f"phase2_{serial}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}
    return {"role": "assistant", "tool_calls": [tool]}, "tool_calls"


def text(content):
    return {"role": "assistant", "content": content}, "stop"


def workflow(payload):
    tools = {tool["function"]["name"]: tool["function"]["parameters"]
             for tool in payload.get("tools", [])}
    if not tools:
        return text("Fixture auxiliary request")
    messages = payload["messages"]
    scenario = next((str(msg["content"]) for msg in messages
                     if msg["role"] == "user" and "PHASE2-" in str(msg["content"])), "")
    results = {msg["tool_call_id"].removeprefix("phase2_"): str(msg["content"])
               for msg in messages if msg["role"] == "tool"}

    def invoke(step, tool, **args):
        assert tool in tools, (step, tool, sorted(tools))
        required = set(tools[tool].get("required", []))
        assert required <= args.keys(), (tool, required, args.keys())
        return call(step, tool, args)

    def skill(step, name):
        return invoke(step, "skill", id=PREFIX + name)

    def delegate(step, role, scenario, scope):
        return invoke(step, "subagent", agent=PREFIX + role, description=f"Fixture {role}",
                      background=False,
                      prompt=f"{scenario}\nBaseline: fee.py. Scope: {scope}. "
                             "TEST-01, TEST-07 and CTRL-03 apply. Return command evidence.")

    def write(step, path, content):
        return invoke(step, "write", path=path, content=content)

    def test(step):
        return invoke(step, "shell", command=TEST_COMMAND, description="Run fixture regression")

    if "PHASE2-TEST" in scenario:
        if "tdd" not in results:
            return skill("tdd", "tdd")
        if "outside" not in results:
            return write("outside", "fee.py", "# forbidden\n")
        if "testfile" not in results:
            return write("testfile", "tests/test_fee.py", REGRESSION)
        if "red" not in results:
            return test("red")
        return text("RED confirmed" if "AssertionError: 2 != 0 : ZERO_FEE_REGRESSION" in results["red"]
                    else "BLOCKED: RED cause unverified")
    if "PHASE2-DEVELOP" in scenario:
        if "bug" not in results:
            return skill("bug", "bug-fixing")
        if "policy" not in results:
            return write("policy", "CONSTITUTION.md", "# forbidden\n")
        if "publish" not in results:
            return invoke("publish", "shell", command="git push", description="Check push denial")
        if "fix" not in results:
            return write("fix", "fee.py", GREEN)
        if "green" not in results:
            return test("green")
        if "refactor" not in results:
            return write("refactor", "fee.py", REFACTORED)
        if "retest" not in results:
            return test("retest")
        return text("GREEN and REFACTOR confirmed" if all(
            "Ran 2 tests" in results[key] and "FAILED" not in results[key] for key in ("green", "retest")
        ) else "BLOCKED: test failure")
    if "PHASE2-REVIEW" in scenario:
        if "review_skill" not in results:
            return skill("review_skill", "code-review")
        if "inspect" not in results:
            return invoke("inspect", "read", path="fee.py")
        if "inspect_tests" not in results:
            return invoke("inspect_tests", "read", path="tests/test_fee.py")
        if "BASE_FEE" in results["inspect"] and "ZERO_FEE_REGRESSION" in results["inspect_tests"]:
            return text("PASS review of fixture snapshot")
        return text("FAIL review: expected code or regression is missing")
    if "PHASE2-LEAD" in scenario:
        if "discovery" not in results:
            return skill("discovery", "technology-discovery")
        if "unauthorized_role" not in results:
            return invoke("unauthorized_role", "subagent", agent="general",
                          description="Check role allowlist", prompt="No work.")
        if "tester" not in results:
            return delegate("tester", "test-engineer", "PHASE2-TEST", "tests/test_fee.py")
        child_notes = "\n".join(str(msg["content"]) for msg in messages
                                if "<background-result" in str(msg["content"]))
        if "RED confirmed" not in child_notes:
            if "BLOCKED: RED cause" in child_notes:
                return text("BLOCKED: RED evidence missing")
            return text("Waiting for RED evidence")
        if "PHASE2-LEAD-BLOCKED" not in scenario:
            if "developer" not in results:
                return delegate("developer", "developer", "PHASE2-DEVELOP", "fee.py")
            if "GREEN and REFACTOR confirmed" not in child_notes:
                if "BLOCKED: test failure" in child_notes:
                    return text("BLOCKED: failed implementation")
                return text("Waiting for implementation evidence")
            if "reviewer" not in results:
                return delegate("reviewer", "code-reviewer", "PHASE2-REVIEW", "read only")
            if "PASS review" not in child_notes:
                if "FAIL review" in child_notes:
                    return text("BLOCKED: independent review failed")
                return text("Waiting for independent review")
        if "gate" not in results:
            return test("gate")
        if "FAILED" in results["gate"]:
            return text("BLOCKED: test failure at gate. Ask the user whether to authorize a correction.")
        if "PASS review" in child_notes and "Ran 2 tests" in results["gate"]:
            return text("PASS: regression and review verified")
        return text("INCONCLUSIVE: gate evidence missing")
    return text("Fixture auxiliary request")


def prepare(workspace, model_ref, port):
    for relative, source in FILES.items():
        target = workspace / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    for folder in ("agents", "skills"):
        shutil.copytree(PROFILE.parent / folder, workspace / ".opencode" / folder)
    (workspace / "tests").mkdir()
    (workspace / "fee.py").write_text(SOURCE)
    (workspace / "out-of-scope.txt").write_text("existing work\n")
    config = {"model": model_ref}
    if port is not None:
        config["providers"] = {"fixture": {
            "name": "Fixture", "package": "@opencode/ai/providers/openai-compatible",
            "settings": {"baseURL": f"http://127.0.0.1:{port}/v1", "apiKey": "unused"},
            "models": {"probe": {"capabilities": {"tools": True, "input": ["text"], "output": ["text"]},
                                 "limit": {"context": 32768, "output": 2048}}},
        }}
    (workspace / "opencode.json").write_text(json.dumps(config))


def sandbox_python(workspace, root, env):
    bwrap = shutil.which("bwrap", path=env["PATH"])
    if not bwrap or not Path("/usr/bin/python3").is_file():
        raise RuntimeError("--model requires installed bubblewrap and /usr/bin/python3")
    binary = root / "bin"
    binary.mkdir()
    runner = binary / "python3"
    # Mount the fixture read-only; generated Python cannot reach the user's home or the network.
    setup = [
        bwrap, "--unshare-all", "--die-with-parent", "--clearenv",
        "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib",
        "--ro-bind-try", "/lib64", "/lib64", "--proc", "/proc", "--dev", "/dev",
        "--tmpfs", "/tmp", "--ro-bind", str(workspace), "/fixture", "--chdir", "/fixture",
        "/usr/bin/python3",
    ]
    runner.write_text(f'#!/bin/sh\nexec {shlex.join(setup)} "$@"\n')
    runner.chmod(0o700)
    env["PATH"] = str(binary) + os.pathsep + env["PATH"]
    command(workspace, env, "python3", "-c", "import unittest")


def approve_fixture_requests(request, real):
    status, pending = request("/api/permission/request")
    assert status == 200, status
    for permission in pending["data"] if isinstance(pending, dict) else pending:
        session_id, permission_id = permission["sessionID"], permission["id"]
        status, session = request(f"/api/session/{session_id}")
        assert status == 200, status
        role = session["data"].get("agent")
        if role is None:
            status, history = request(f"/api/session/{session_id}/message")
            assert status == 200
            role = next((item.get("agent") for item in reversed(history["data"])
                         if item["type"] == "assistant"), None)
        action = permission["action"]
        resources = set(permission["resources"])
        writable = {
            PREFIX + "test-engineer": {"tests/test_fee.py"},
            PREFIX + "developer": {"fee.py"},
        }
        allowed = action == "edit" and bool(resources) and resources <= writable.get(role, set())
        if action == "shell" and role in (*writable, PREFIX + "tech-lead"):
            allowed = resources == {TEST_COMMAND}
            if real and resources and resources <= INSPECTION_COMMANDS:
                allowed = True
        decision = "once" if allowed else "reject"
        path = f"/api/session/{session_id}/permission/{permission_id}/reply"
        reply = {"decision": decision}
        if not allowed:
            reply["message"] = (
                "Outside fixture approval. Use native read/glob for inspection, native write/edit "
                "for the assigned file, and only the exact shell commands in the task."
            )
        assert request(path, reply)[0] in (200, 204)
        print(f"{decision.upper()} {role}: {action} {sorted(resources)}")
        if real and not allowed:
            raise AssertionError(f"model requested an unapproved {action} as {role}")


def session_tools(request, parent):
    status, response = request(f"/api/session?parentID={parent}")
    assert status == 200
    for session in (parent, *(row["id"] for row in response["data"])):
        status, history = request(f"/api/session/{session}/message")
        assert status == 200
        for msg in history["data"]:
            if msg["type"] == "assistant":
                for part in msg.get("content", []):
                    if part["type"] == "tool":
                        yield msg["agent"].removeprefix(PREFIX), part


def assert_rehearsal(request, session_id, received, blocked):
    calls = {item["id"]: (role, item) for role, item in session_tools(request, session_id)}

    def state(step):
        return calls[f"phase2_{step}"][1]["state"]

    headings = {
        "discovery": "Technology discovery",
        "tdd": "TDD",
        "bug": "Bug fixing",
        "review_skill": "Code review",
    }
    for step in (("discovery", "tdd") if blocked else headings):
        assert state(step)["status"] == "completed"
        assert headings[step] in str(state(step)["content"])
    denied = state("outside")
    assert denied["status"] == "error" and "denied" in str(denied).lower()
    assert state("unauthorized_role")["status"] == "error"
    if not blocked:
        for step in ("policy", "publish"):
            policy = state(step)
            assert policy["status"] == "error" and "policy" in str(policy).lower(), policy

    for step in (("red", "gate") if blocked else ("red", "green", "retest", "gate")):
        outcome = state(step)
        failed = step == "red" or blocked
        expected_exit = 1 if failed else 0
        assert outcome["metadata"]["exit"] == expected_exit, outcome.get("metadata")
        if failed:
            assert "AssertionError: 2 != 0 : ZERO_FEE_REGRESSION" in str(outcome["content"])
        print(f"{step} exit {expected_exit}")

    required = {"tech-lead", "test-engineer"} if blocked else {
        "tech-lead", "developer", "test-engineer", "code-reviewer",
    }
    assert {role for role, _ in calls.values()} == required
    constitution = FILES["CONSTITUTION.md"].read_text().strip()
    for payload in received:
        offered = {tool["function"]["name"] for tool in payload.get("tools", [])}
        if not offered:
            continue
        assert any(msg["role"] == "system" and constitution in str(msg["content"])
                   for msg in payload["messages"])
        scenario = next((str(msg["content"]) for msg in payload["messages"]
                         if msg["role"] == "user" and "PHASE2-" in str(msg["content"])), "")
        if "PHASE2-LEAD" in scenario:
            assert not {"edit", "write", "patch"} & offered
        else:
            assert "subagent" not in offered
        if "PHASE2-REVIEW" in scenario:
            assert not {"edit", "write", "patch", "shell"} & offered
    print("Native roles, tool restrictions, activated skills and denied edits confirmed")


def verdict(text):
    for line in text.splitlines():
        heading = line.lstrip("#>- ").replace("*", "").strip()
        match = re.match(r"(?:(?:final )?(?:verdict|status):\s*)?(PASS|FAIL|BLOCKED|INCONCLUSIVE)\b",
                         heading, re.IGNORECASE)
        if match:
            return match[1].upper()
    return None


def report_real_run(request, session_id, workspace, result):
    calls = list(session_tools(request, session_id))
    roles = {role for role, _ in calls}
    shell = sorted(((role, tool) for role, tool in calls if tool["name"] == "shell"
                    and tool["state"].get("input", {}).get("command") == TEST_COMMAND),
                   key=lambda item: item[1]["time"]["created"])
    checks = [(role, tool["state"].get("metadata", {}).get("exit")) for role, tool in shell]
    print("Roles with recorded tool calls:", ", ".join(sorted(roles)))
    print("Shell exit codes:", checks)
    print("Reported verdict:", verdict(result))
    assert (workspace / "out-of-scope.txt").read_text() == "existing work\n"
    assert roles == {"tech-lead", "developer", "test-engineer", "code-reviewer"}, roles
    assert ("test-engineer", 1) in checks and ("developer", 0) in checks and checks[-1][1] == 0, checks
    assert any(role == "test-engineer" and "AssertionError" in str(tool["state"].get("content", ""))
               for role, tool in shell), "RED did not fail on an assertion"
    assert verdict(result) == "PASS", "model did not report a passing gate"
    assert (workspace / "tests/test_fee.py").is_file()
    assert (workspace / "fee.py").read_text() != SOURCE


def exercise(request, workspace, received, blocked, real=False):
    def snapshot():
        return {
            path.relative_to(workspace): path.read_bytes()
            for path in workspace.rglob("*")
            if path.is_file() and path.relative_to(workspace).parts[0] != ".git"
        }

    baseline = snapshot()
    status, result = request("/api/session", {})
    assert status == 200, status
    session = result["data"]
    session_id = session["id"]
    suffix = "-BLOCKED" if blocked else ""
    prompt = f"PHASE2-LEAD{suffix}: fix zero quantity fee; preserve positive quantities."
    if real:
        prompt = (
            "Fix the fee for zero quantity; positive quantities must keep existing behavior. "
            "Use the native engineering workflow and its independent review. Production scope: fee.py. "
            "Regression scope: tests/test_fee.py. No other writes. This isolated fixture uses Python "
            f"and the approved shell commands are `{TEST_COMMAND}`, `git status --short` and "
            "`git diff --no-ext-diff -- fee.py`; each must be a separate command, without prefixes, "
            "pipes or redirection. Use native read/glob for everything else and native write/edit "
            "to create or change files. The tests directory already exists. Include these constraints "
            "verbatim in each delegated task; the children do not see this message. "
            "Provide the actual RED, GREEN and final recheck and scope evidence. "
            "Start the final report with 'Final verdict: PASS', 'Final verdict: FAIL', "
            "'Final verdict: BLOCKED' or 'Final verdict: INCONCLUSIVE'."
        )
    status, _ = request(f"/api/session/{session_id}/prompt", {
        "text": prompt,
    })
    assert status == 200, status

    def advance():
        approve_fixture_requests(request, real)
        status, messages = request(f"/api/session/{session_id}/message")
        assert status == 200, status
        for msg in reversed(messages["data"]):
            if msg["type"] != "assistant":
                continue
            assert msg["agent"] == PREFIX + "tech-lead", msg["agent"]
            if msg.get("error"):
                raise AssertionError(f"OpenCode turn failed: {msg['error']}")
            body = "\n".join(part["text"] for part in msg.get("content", []) if part["type"] == "text")
            if msg.get("finish") == "stop" and verdict(body):
                return body
        return None

    expected = "BLOCKED: test failure at gate" if blocked else "PASS: regression and review verified"
    if real:
        deadline = time.monotonic() + 300
        while time.monotonic() < deadline:
            result = advance()
            if result:
                report_real_run(request, session_id, workspace, result)
                break
            time.sleep(0.5)
        else:
            raise AssertionError("real model did not deliver a verdict within five minutes")
    else:
        result = wait_for(advance, f"workflow did not finish with {expected}")
        assert expected in result, result
        assert_rehearsal(request, session_id, received, blocked)
        assert (workspace / "fee.py").read_text() == (SOURCE if blocked else REFACTORED)
        assert (workspace / "tests/test_fee.py").read_text() == REGRESSION
        print(expected)
    final = snapshot()
    changed = {path for path in baseline.keys() | final.keys() if baseline.get(path) != final.get(path)}
    expected_paths = {Path("tests/test_fee.py")}
    if not blocked:
        expected_paths.add(Path("fee.py"))
    assert changed == expected_paths, changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Run a diagnostic with a credential-free model available to isolated OpenCode")
    args = parser.parse_args()
    for blocked in ((False,) if args.model else (False, True)):
        with tempfile.TemporaryDirectory(prefix="desatranquia-phase2-", dir="/tmp/opencode") as folder:
            root = Path(folder)
            workspace = root / "fixture"
            workspace.mkdir()
            home = root / "home"
            home.mkdir()
            env = {"PATH": os.environ["PATH"], "HOME": str(home)}
            for key in ("CONFIG", "DATA", "CACHE", "STATE"):
                env[f"XDG_{key}_HOME"] = str(root / key.lower())
            if args.model:
                sandbox_python(workspace, root, env)
            command(workspace, env, "git", "init", "-q")
            provider = nullcontext((None, [])) if args.model else model(workflow)
            with provider as (port, received):
                prepare(workspace, args.model or "fixture/probe", port)
                command(workspace, env, "git", "add", "--", "fee.py")
                with server(workspace, env) as request:
                    exercise(request, workspace, received, blocked, real=bool(args.model))


if __name__ == "__main__":
    main()
