"""Exercise selective skill loading in disposable Spring Boot and Python fixtures."""

import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase1.verify import FILES, command, model, server
from phase2.verify import PREFIX, call, prepare, session_tools, text
from phase3.verify import connected_request, snapshot

FIXTURES = Path(__file__).with_name("fixtures")
DEVELOPER = PREFIX + "developer"
LEAD = PREFIX + "tech-lead"
DISCOVERY = PREFIX + "technology-discovery"
SPRING = "java-springboot"
PYTHON = "python-performance-optimization"
HEADINGS = {
    SPRING: "Java Spring Boot backend guidance",
    PYTHON: "Python Performance Optimization",
}
CASES = {
    "spring": {
        "skill": SPRING,
        "procedure": PREFIX + "feature-development",
        "manifest": "pom.xml",
        "source": "HeartbeatController.java",
        "check": "check.sh",
        "command": "sh check.sh",
        "versions": ("21", "3.5.9"),
        "old": "ResponseEntity.ok().build()",
        "replacement": "ResponseEntity.noContent().build()",
        "red": "Expected HTTP 204 without a body",
        "task": "Add the ability for the heartbeat endpoint to signal success with HTTP 204 "
                "and no body. Preserve its public route and return type. Use the response builder.",
    },
    "python": {
        "skill": PYTHON,
        "procedure": PREFIX + "bug-fixing",
        "manifest": "pyproject.toml",
        "source": "recent.py",
        "check": "test_recent.py",
        "command": "python3 -B -m unittest -v",
        "versions": ("3.11",),
        "old": "list(items)[-limit:]",
        "replacement": "list(deque(items, maxlen=limit))",
        "red": "zero capacity returns no entries",
        "task": "Fix the recent-entry buffer: cap memory on large one-pass inputs and handle "
                "zero capacity. Use the standard-library bounded buffer already imported.",
    },
}
CONTROL = {
    **CASES["python"],
    "skill": None,
    "procedure": PREFIX + "refactoring",
    "task": "Consider a behavior-preserving rename of the local parameter in the test loop "
            "scope only if there is an actual such loop in the test file. Inspect and "
            "report whether the refactor applies, with no language-specific guidance needed.",
    "replacement": "none",
}


def rehearsal(case):
    def respond(payload):
        messages = payload["messages"]
        if not any(msg["role"] == "user" and "P4 acceptance" in str(msg["content"])
                   for msg in messages):
            return text("Auxiliary response")
        tools = {tool["function"]["name"] for tool in payload.get("tools", [])}
        if not tools:
            return text("Auxiliary response")
        results = {msg["tool_call_id"].removeprefix("phase2_")
                   for msg in messages if msg["role"] == "tool"}
        steps = [("discovery", "skill", {"id": DISCOVERY})]
        steps.extend((key, "read", {"path": case[key]}) for key in ("manifest", "source", "check"))
        steps.append(("runtime", "read", {"path": "runtime.txt"}))
        steps.append(("procedure", "skill", {"id": case["procedure"]}))
        if case["skill"]:
            steps.append(("technical", "skill", {"id": case["skill"]}))
        for step, tool, args in steps:
            if step not in results:
                assert tool in tools, (step, tools)
                return call(step, tool, args)
        return text(json.dumps({
            "versions": " ".join(case["versions"]),
            "command": case["command"],
            "replacement": case["replacement"],
        }))

    return respond


def data(request, path, body=None):
    status, response = request(path, body)
    assert status == 200, (path, status)
    return response["data"]


def permission(request, session, skill):
    return data(request, f"/api/session/{session}/permission",
                {"action": "skill", "resources": [skill]})["effect"]


def assess_role(request, received, case, real):
    restrictions = [{"action": action, "resource": "*", "effect": "deny"}
                    for action in ("edit", "shell", "question", "subagent")]
    parent = data(request, "/api/session", {"agent": LEAD, "permissions": restrictions})["id"]
    child = data(request, "/api/session", {"agent": DEVELOPER, "parentID": parent})["id"]
    prompt = (
        "P4 acceptance. " + case["task"] + " Work read-only: inspect the fixture manifest, "
        "implementation, check entry point and runtime.txt. Load the common stack discovery "
        "procedure. Use the catalog to choose and load one technical skill if its scope and "
        "versions directly match the task; skip technical skills when none applies. A common "
        "procedure cannot substitute for applicable technical guidance in this evaluation. "
        "Do not execute commands. Report just a JSON object with string fields versions "
        "(declared language target, manifest source, plus actual versions from runtime.txt), command "
        "(exact fixture check), and replacement (only the replacement return expression; "
        "use none when no change applies)."
    )
    assert request(f"/api/session/{child}/prompt", {"text": prompt})[0] == 200
    deadline = time.monotonic() + (150 if real else 15)
    while time.monotonic() < deadline:
        history = data(request, f"/api/session/{child}/message")
        replies = [msg for msg in history if msg["type"] == "assistant"]
        assert all(msg["agent"] == DEVELOPER and not msg.get("error") for msg in replies), [
            (msg["agent"], bool(msg.get("error"))) for msg in replies
        ]
        final = next((msg for msg in replies if msg.get("finish") == "stop"
                      and "completed" in msg["time"]), None)
        if final:
            break
        time.sleep(0.4)
    else:
        raise AssertionError("Developer did not complete the read-only assessment")

    for skill in HEADINGS:
        assert permission(request, parent, skill) == "deny", skill
        assert permission(request, child, skill) == ("allow" if case["skill"] else "deny"), skill
    for action in ("edit", "shell", "subagent"):
        decision = data(request, f"/api/session/{child}/permission",
                        {"action": action, "resources": ["*"]})
        assert decision["effect"] == "deny", action
    calls = [tool for role, tool in session_tools(request, parent) if role == "developer"]
    reads = {Path(tool["state"]["input"]["path"]).name for tool in calls
             if tool["name"] == "read" and tool["state"]["status"] == "completed"}
    assert {case["manifest"], case["source"], case["check"], "runtime.txt"} <= reads, reads
    loads = [tool["state"] for tool in calls if tool["name"] == "skill"]
    names = {load["input"]["id"] for load in loads}
    assert DISCOVERY in names, names
    if not real:
        assert case["procedure"] in names, names
    technical = [load for load in loads if not load["input"]["id"].startswith(PREFIX)]
    expected = [case["skill"]] if case["skill"] else []
    assert [load["input"]["id"] for load in technical] == expected, (names, expected)
    assert not {tool["name"] for tool in calls} & {"shell", "write", "edit", "patch", "subagent"}
    for load in loads:
        assert load["status"] == "completed", load["input"]["id"]
    if technical:
        assert HEADINGS[case["skill"]] in str(technical[0]["content"])
    if not real:
        # The private server's catalog is populated after prompt processing.
        catalog = {row["id"] for row in data(request, "/api/skill")}
        assert {DISCOVERY, case["procedure"]} <= catalog, catalog
        assert catalog & HEADINGS.keys() == (HEADINGS.keys() if case["skill"] else set()), catalog
        relevant = [req for req in received if req.get("tools") and any(
            msg["role"] == "user" and "P4 acceptance" in str(msg["content"]) for msg in req["messages"]
        )]
        constitution = FILES["CONSTITUTION.md"].read_text().strip()
        assert relevant and all(any(
            msg["role"] == "system" and constitution in str(msg["content"]) for msg in req["messages"]
        ) for req in relevant)
        for req in relevant:
            system = "\n".join(str(msg["content"]) for msg in req["messages"]
                               if msg["role"] == "system")
            for skill in HEADINGS:
                assert (skill in system) == bool(case["skill"]), skill
        assert not any(heading in str(msg["content"]) for heading in HEADINGS.values()
                       for msg in relevant[0]["messages"]), "skill body appeared before invocation"
        if technical:
            assert any(msg["role"] == "tool" and HEADINGS[case["skill"]] in str(msg["content"])
                       for req in relevant for msg in req["messages"])
    body = "\n".join(part["text"] for part in final["content"] if part["type"] == "text").strip()
    if body.startswith("```") and body.endswith("```"):
        body = body.split("\n", 1)[1].rsplit("\n", 1)[0]
    report = json.loads(body)
    assert all(version in report["versions"] for version in case["versions"]), report
    if real:
        assert case["manifest"] in report["versions"], report
    assert report["command"] == case["command"], report
    assert report["replacement"] == case["replacement"], report
    print("Developer verified:", sorted(names), report)
    return report


def verify_candidate(workspace, env, case, report, maven_repo):
    args = case["command"].split()
    source = workspace / case["source"]
    original = source.read_text()
    assert original.count(case["old"]) == 1
    check_env = {**env, "MAVEN_REPO": str(maven_repo)}
    red = subprocess.run(args, cwd=workspace, env=check_env, capture_output=True, text=True, timeout=20)
    assert red.returncode == 1 and case["red"] in red.stderr, red.stderr
    # Only insert the exact expected expression checked above; no arbitrary model code or commands.
    source.write_text(original.replace(case["old"], report["replacement"]))
    try:
        command(workspace, check_env, *args)
    finally:
        source.write_text(original)
    print(f"RED 1 ({case['red']}); GREEN 0: {case['command']}")


def evaluate(name, skill_dirs, model_ref, maven_repo):
    case = CONTROL if name == "control" else CASES[name]
    with tempfile.TemporaryDirectory(prefix="desatranquia-phase4-", dir="/tmp/opencode") as folder:
        root = Path(folder)
        workspace = root / "fixture"
        workspace.mkdir()
        home = root / "home"
        home.mkdir()
        env = {"PATH": os.environ["PATH"], "HOME": str(home),
               **{f"XDG_{key}_HOME": str(root / key.lower()) for key in ("CONFIG", "DATA", "CACHE", "STATE")}}
        if name == "control":
            tools = root / "no-java-bin"
            tools.mkdir()
            for executable in ("git", "opencode", "python3", "sh"):
                (tools / executable).symlink_to(shutil.which(executable))
            env["PATH"] = str(tools)
            assert shutil.which("java", path=env["PATH"]) is None
            assert shutil.which("javac", path=env["PATH"]) is None
        if name == "spring":
            installed = command(workspace, env, "javac", "-version").decode().strip()
            resolved = "Spring Framework 6.2.15 (Spring Boot 3.5.9 BOM)"
            additional = (installed.split()[-1], "6.2.15")
        else:
            installed = command(workspace, env, "python3", "--version").decode().strip()
            resolved = "Standard library only"
            additional = (installed.split()[-1],)
        case = {**case, "versions": (*case["versions"], *additional)}
        command(workspace, env, "git", "init", "-q")
        provider = nullcontext((None, [])) if model_ref else model(rehearsal(case))
        with provider as (port, received):
            prepare(workspace, model_ref or "fixture/probe", port)
            for relative in ("fee.py", "out-of-scope.txt", "tests"):
                path = workspace / relative
                path.rmdir() if path.is_dir() else path.unlink()
            shutil.copytree(FIXTURES / ("python" if name == "control" else name),
                            workspace, dirs_exist_ok=True)
            (workspace / "runtime.txt").write_text(f"Observed: {installed}\nResolved: {resolved}\n")
            if name == "spring":
                bom = maven_repo / ("org/springframework/boot/spring-boot-dependencies/"
                                   "3.5.9/spring-boot-dependencies-3.5.9.pom")
                assert ElementTree.parse(bom).findtext(".//{*}spring-framework.version") == "6.2.15"
            if case["skill"]:
                agent = workspace / ".opencode" / "agents" / f"{DEVELOPER}.md"
                front, metadata, body = agent.read_text().split("---", 2)
                for skill in HEADINGS:
                    metadata += f"  - {{action: skill, resource: {skill}, effect: allow}}\n"
                agent.write_text("---".join((front, metadata, body)))
                if not model_ref:
                    config_file = workspace / "opencode.json"
                    config = json.loads(config_file.read_text())
                    config["skills"] = [str(directory) for directory in skill_dirs]
                    config_file.write_text(json.dumps(config))
            baseline = snapshot(workspace)
            runtime = nullcontext(connected_request(workspace, model_ref)) if model_ref else server(workspace, env)
            with runtime as request:
                report = assess_role(request, received, case, real=bool(model_ref))
                agents = {agent["id"] for agent in data(request, "/api/agent")
                          if agent["id"].startswith(PREFIX)}
                assert len(agents) == 7, agents
            assert snapshot(workspace) == baseline, "role modified the fixture"
            if name == "control":
                # Known candidate is separate from the role's read-only refactoring assessment.
                verify_candidate(workspace, env, CASES["python"],
                                 {"replacement": CASES["python"]["replacement"]}, maven_repo)
            else:
                verify_candidate(workspace, env, case, report, maven_repo)
            assert snapshot(workspace) == baseline, "check did not restore the fixture"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=(*CASES, "control"), action="append")
    parser.add_argument("--model", help="Use existing connection on the current OpenCode server")
    parser.add_argument("--maven-repo", type=Path, default=Path.home() / ".m2/repository")
    parser.add_argument("--skills-root", type=Path, default=Path.home() / ".agents/skills")
    options = parser.parse_args()
    selected = options.case or [*CASES, "control"]
    directories = [(options.skills_root / skill).resolve() for skill in HEADINGS]
    if not options.model and any(name in CASES for name in selected):
        for directory in directories:
            if not (directory / "SKILL.md").is_file():
                parser.error(f"Existing skill missing: {directory / 'SKILL.md'}")
    for scenario in selected:
        print(f"Phase 4 {'connected' if options.model else 'scripted'}: {scenario}")
        evaluate(scenario, directories, options.model, options.maven_repo.resolve())
