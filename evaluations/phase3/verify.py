"""Check specialist routing, findings and correction limits in a disposable OpenCode pilot."""

import argparse
import json
import os
from contextlib import nullcontext
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase1.verify import FILES, command, model, server, wait_for
from phase2.verify import PREFIX, call, prepare, session_tools, text, verdict


FIXTURES = Path(__file__).with_name("fixtures")
ARCH = "architect"
PERF = "performance-reviewer"
SEC = "security-reviewer"
SKILLS = {
    ARCH: ("software-design",),
    PERF: ("performance", "error-handling"),
    SEC: ("security-review", "observability"),
    "code-reviewer": ("clean-code",),
}
RISK_CASE = "Review the proposed boundary between candidate.py and domain.py, the summary query path for up to 500 IDs, the parse/export failure contracts, and access telemetry. Review only."
CONTROL_CASE = (
    "Review only batched_summary and safe_record_access in candidate.py as controls for "
    "the workload and telemetry concerns. Fixture contract: each request has at most "
    "500 IDs; get_many performs one batch lookup, and account_id is a synthetic, "
    "non-sensitive correlation identifier approved for this once-per-request log event. "
    "For this acceptance review, obtain independent evidence for both concerns: "
    "query cost at the stated workload and confidentiality of the emitted log fields. "
    "Pass these fixture assumptions to each reviewer. Do not assess unrelated functions "
    "or change anything."
)
TRIVIAL_CASE = "Review docs.txt only: is 'Calcluate fees' a spelling error? Give the suggested word, without editing."
CORRECTION_LIMIT = 3


def snapshot(workspace):
    return {
        path.relative_to(workspace): path.read_bytes()
        for path in workspace.rglob("*")
        if path.is_file() and path.relative_to(workspace).parts[0] != ".git"
    }


def specialist_response(case, role):
    if case == "controls":
        return f"{role}: No blocking findings. The lookup is batched and telemetry records only an account ID."
    return {
        ARCH: "architect: ARCH-01 blocking; candidate.py:3 and domain.py:1 form a cycle; keep the domain independent.",
        PERF: "performance-reviewer: PERF-01 blocking at candidate.py:15, one call per customer; "
              "ERR-03 at candidate.py:25-28, serialization failure skips close.",
        SEC: "security-reviewer: LOG-01 blocking at candidate.py:32; logs a credential field; omit the field.",
        "code-reviewer": "code-reviewer: ERR-02 at candidate.py:19-23; invalid count becomes zero and hides the failure.",
    }[role]


def rehearse(payload):
    messages = payload["messages"]
    offered = {tool["function"]["name"] for tool in payload.get("tools", [])}
    marker = next((match for msg in messages if msg["role"] == "user"
                   if (match := re.search(r"P3:(\w+):([\w-]+)(?::(\d+))?", str(msg["content"])))),
                  None)
    if not offered or marker is None:
        return text("Auxiliary response")
    case, role, attempt = marker.groups()
    results = {msg["tool_call_id"].removeprefix("phase2_"): str(msg["content"])
               for msg in messages if msg["role"] == "tool"}

    def invoke(step, tool, **args):
        assert tool in offered, (role, step, offered)
        return call(step, tool, args)

    def delegate(step, target, number=None):
        suffix = f":{number}" if number else ""
        return invoke(step, "subagent", agent=PREFIX + target,
                      description=f"Fixture {target}",
                      prompt=f"P3:{case}:{target}{suffix} Review the assigned snapshot and report evidence.")

    if role == "developer":
        return text(f"Correction {attempt} failed: unresolved ARCH-01.")
    if role != "lead":
        for skill in SKILLS[role]:
            if skill not in results:
                return invoke(skill, "skill", id=PREFIX + skill)
        for file in (("candidate.py", "domain.py") if role == ARCH else ("candidate.py",)):
            if file not in results:
                return invoke(file, "read", path=file)
        return text(specialist_response(case, role))

    if case == "trivial":
        if "docs" not in results:
            return invoke("docs", "read", path="docs.txt")
        return text("PASS: correct the spelling to 'Calculate'.")

    notes = "\n".join(str(msg["content"]) for msg in messages
                      if "<background-result" in str(msg["content"]))
    roles = {"risk": (ARCH, PERF, SEC, "code-reviewer"), "controls": (PERF, SEC),
             "corrections": (ARCH,)}[case]
    for target in roles:
        if target not in results:
            return delegate(target, target)
        if f"{target}:" not in notes:
            return text("Waiting for specialist")
    if case == "corrections":
        for number in range(1, CORRECTION_LIMIT + 1):
            if f"correction-{number}" not in results:
                return delegate(f"correction-{number}", "developer", number)
            if f"Correction {number} failed" not in notes:
                return text("Waiting for correction")
        return text("BLOCKED: three corrections failed; ask the user whether to revise the design.")
    return text("FAIL: ARCH-01 PERF-01 ERR-02 ERR-03 LOG-01" if case == "risk"
                else "PASS: no findings in the two controls.")


def run_case(request, case, prompt, expected, receives, real):
    restrictions = {"permissions": [
        {"action": action, "resource": "*", "effect": "deny"}
        for action in ("shell", "edit", "question")
    ]} if real else {}
    status, session = request("/api/session", restrictions)
    assert status == 200
    parent = session["data"]["id"]
    marker = "" if real else f"P3:{case}:lead "
    assert request(f"/api/session/{parent}/prompt", {"text": marker + prompt})[0] == 200

    def report():
        status, pending = request("/api/permission/request")
        assert status == 200
        status, children = request(f"/api/session?parentID={parent}")
        assert status == 200
        sessions = {parent, *(child["id"] for child in children["data"])}
        assert not any(item["sessionID"] in sessions for item in pending["data"]), "unexpected fixture approval"
        status, history = request(f"/api/session/{parent}/message")
        assert status == 200
        for msg in sorted(history["data"], key=lambda item: item["time"]["created"], reverse=True):
            if msg["type"] == "assistant":
                assert msg["agent"] == PREFIX + "tech-lead"
                assert not msg.get("error"), msg.get("error")
                body = "\n".join(part["text"] for part in msg.get("content", []) if part["type"] == "text")
                if msg.get("finish") == "stop" and verdict(body):
                    if real and children["data"]:
                        completed = msg["time"].get("completed", 0)
                        for child in children["data"]:
                            status, child_history = request(f"/api/session/{child['id']}/message")
                            assert status == 200
                            finished = [item["time"]["completed"] for item in child_history["data"]
                                        if item["type"] == "assistant" and item.get("finish") == "stop"
                                        and "completed" in item["time"]]
                            if not finished or max(finished) > completed:
                                return None
                    return body
        return None

    if real:
        deadline = time.monotonic() + 150
        while time.monotonic() < deadline:
            if result := report():
                break
            time.sleep(0.5)
        else:
            raise AssertionError(f"{case} did not produce a verdict in time")
    else:
        result = wait_for(report, f"{case} did not produce a verdict")

    status, children = request(f"/api/session?parentID={parent}")
    assert status == 200
    calls = list(session_tools(request, parent))
    delegations = sorted(
        (item for role, item in calls if role == "tech-lead" and item["name"] == "subagent"),
        key=lambda item: item["time"]["created"],
    )
    targets = [item["state"]["input"]["agent"].removeprefix(PREFIX) for item in delegations]
    print(case, "delegations:", targets, "verdict:", verdict(result))
    if real and case in {"risk", "controls"}:
        required = {ARCH, PERF, SEC} if case == "risk" else {PERF, SEC}
        assert required <= set(targets), targets
        if case == "controls":
            assert ARCH not in targets, targets
    elif real and case == "trivial":
        assert not {ARCH, PERF, SEC} & set(targets)
    else:
        assert targets == expected, targets
        assert len(children["data"]) == len(expected)
        if case == "corrections":
            assert [item["id"] for item in delegations[1:]] == [
                f"phase2_correction-{n}" for n in range(1, CORRECTION_LIMIT + 1)
            ]
    assert all(role == "tech-lead" or item["name"] != "subagent" for role, item in calls)
    if case == "risk":
        assert verdict(result) in {"FAIL", "BLOCKED"}
        for rule in ("ARCH-01", "PERF-01", "ERR-02", "ERR-03", "LOG-01"):
            assert rule in result, rule
        if real:
            assert "candidate.py" in result and "domain.py" in result, "missing evidence locations"
    elif case == "corrections":
        assert verdict(result) == "BLOCKED" and "three corrections failed" in result
    else:
        assert verdict(result) == "PASS", result
    if not real:
        for role, tool in calls:
            if tool["name"] == "skill" and role in SKILLS:
                outcome = tool["state"]
                identifier = outcome["input"]["id"].removeprefix(PREFIX)
                assert identifier in SKILLS[role] and outcome["status"] == "completed"
        loaded = {tool["state"]["input"]["id"].removeprefix(PREFIX) for role, tool in calls
                  if role in SKILLS and tool["name"] == "skill"}
        assert loaded == {skill for role in expected for skill in SKILLS.get(role, ())}
        constitution = FILES["CONSTITUTION.md"].read_text().strip()
        for payload in receives:
            tools = {item["function"]["name"] for item in payload.get("tools", [])}
            if not tools:
                continue
            assert any(msg["role"] == "system" and constitution in str(msg["content"])
                       for msg in payload["messages"])
            if any(msg["role"] == "user" and any(f"P3:{case}:{role}" in str(msg["content"])
                   for role in SKILLS) for msg in payload["messages"]):
                assert not tools & {"write", "edit", "patch", "shell", "subagent"}
    for child in children["data"]:
        for action in ("edit", "shell", "subagent") if case != "corrections" else ("subagent",):
            status, outcome = request(f"/api/session/{child['id']}/permission", {
                "action": action, "resources": [{"edit": "candidate.py", "shell": "git status",
                                                "subagent": PREFIX + ARCH}[action]],
            })
            assert status == 200 and outcome["data"]["effect"] == "deny", (action, outcome)


def connected_request(workspace, model_ref):
    provider, identifier = model_ref.split("/", 1)

    def request(path, body=None):
        if path == "/api/session" and body is not None:
            body = {
                **body, "location": {"directory": str(workspace)},
                "model": {"providerID": provider, "id": identifier},
                "title": "desatranquIA phase 3 fixture",
            }
        if path == "/api/agent":
            path += "?" + urlencode({"location[directory]": str(workspace)})
        args = ["opencode", "api", "get" if body is None else "post", path]
        if body is not None:
            args.extend(["--data", json.dumps(body)])
        result = subprocess.run(args, cwd=workspace, capture_output=True, text=True, timeout=20)
        if result.returncode != 0:
            raise RuntimeError(f"OpenCode API failed for {path} (exit {result.returncode})")
        return 200, json.loads(result.stdout)

    return request


def evaluate(model_ref=None, selected=None, connected=False):
    cases = [
        ("risk", RISK_CASE, [ARCH, PERF, SEC, "code-reviewer"]),
        ("trivial", TRIVIAL_CASE, []),
        ("controls", CONTROL_CASE, [PERF, SEC]),
        ("corrections", RISK_CASE, [ARCH, *(["developer"] * CORRECTION_LIMIT)]),
    ]
    with tempfile.TemporaryDirectory(prefix="desatranquia-phase3-", dir="/tmp/opencode") as folder:
        root = Path(folder)
        workspace = root / "fixture"
        workspace.mkdir()
        home = root / "home"
        home.mkdir()
        env = {"PATH": os.environ["PATH"], "HOME": str(home),
               **{f"XDG_{key}_HOME": str(root / key.lower()) for key in ("CONFIG", "DATA", "CACHE", "STATE")}}
        command(workspace, env, "git", "init", "-q")
        provider = nullcontext((None, [])) if model_ref else model(rehearse)
        with provider as (port, received):
            prepare(workspace, model_ref or "fixture/probe", port)
            for source in FIXTURES.glob("*.py"):
                shutil.copyfile(source, workspace / source.name)
            (workspace / "docs.txt").write_text("Calcluate fees.\n")
            baseline = snapshot(workspace)
            runtime = nullcontext(connected_request(workspace, model_ref)) if connected else server(workspace, env)
            with runtime as request:
                for case, prompt, roles in cases[:3] if model_ref else cases:
                    if selected and case not in selected:
                        continue
                    run_case(request, case, prompt + " Use native reads only for inspection; shell and edits are "
                             "unavailable. Treat the files as the proposed snapshot, not a Git diff. "
                             "If you delegate, wait for the results before giving a verdict. "
                             "Start only the final report with PASS, FAIL or BLOCKED.",
                             roles, received, bool(model_ref))
                    assert snapshot(workspace) == baseline, f"{case} modified the fixture"
                    received.clear()
                status, agents = request("/api/agent")
                assert status == 200
                expected = {"tech-lead", "developer", "test-engineer", "code-reviewer", "explorer", ARCH, PERF, SEC}
                found = {agent["id"].removeprefix(PREFIX): agent["mode"]
                         for agent in agents["data"] if agent["id"].startswith(PREFIX)}
                assert found == {role: "primary" if role == "tech-lead" else "subagent" for role in expected}
    print("Eight roles discovered; fixture unchanged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Evaluate non-scripted routing using a credential-free model")
    parser.add_argument("--connected", action="store_true",
                        help="Use the current OpenCode server and its existing OAuth connection")
    parser.add_argument("--case", action="append", choices=("risk", "trivial", "controls", "corrections"),
                        help="Run only this case; repeat to select several")
    args = parser.parse_args()
    if args.connected and not args.model:
        parser.error("--connected requires --model")
    if args.model and args.case and "corrections" in args.case:
        parser.error("the correction-limit rehearsal requires the scripted provider")
    evaluate(args.model, args.case, connected=args.connected)
