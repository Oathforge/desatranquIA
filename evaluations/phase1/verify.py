"""Exercise the local V2 profile using a disposable Git repository and OpenCode server."""

import base64
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
from threading import Thread
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener


ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "profiles/local-v2/opencode.jsonc"
FILES = {
    "AGENTS.md": ROOT / "AGENTS.md",
    "CONSTITUTION.md": ROOT / "CONSTITUTION.md",
    ".opencode/opencode.jsonc": PROFILE,
}
READ_PROMPT = "phase1-read-fixture"
FIXTURE_CHILD = "desatranquia-fixture-child"
FIXTURE_SKILL = "desatranquia-fixture-skill"


def read_fixture(payload):
    last = payload["messages"][-1]
    available = {tool["function"]["name"] for tool in payload.get("tools", [])}
    if last["role"] == "user" and READ_PROMPT in str(last["content"]) and "read" in available:
        calls = [
            {"index": i, "id": f"fixture_read_{i}", "type": "function",
             "function": {"name": "read", "arguments": json.dumps({"path": path})}}
            for i, path in enumerate(("user-work.txt", ".env"))
        ]
        return {"role": "assistant", "tool_calls": calls}, "tool_calls"
    return {"role": "assistant", "content": "fixture complete"}, "stop"


@contextmanager
def model(respond=read_fixture):
    received = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            received.append(payload)
            delta, finish = respond(payload)
            chunks = [{"delta": delta, "finish_reason": None}, {"delta": {}, "finish_reason": finish}]
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for choice in chunks:
                event = {"id": "fixture", "object": "chat.completion.chunk",
                         "created": 1, "model": "probe", "choices": [{"index": 0, **choice}]}
                self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as endpoint:
        worker = Thread(target=endpoint.serve_forever)
        worker.start()
        try:
            yield endpoint.server_port, received
        finally:
            endpoint.shutdown()
            worker.join()


def command(workspace, env, *args):
    return subprocess.run(
        args, cwd=workspace, env=env, check=True, capture_output=True, timeout=20,
    ).stdout


def free_port():
    with socket.socket() as address:
        address.bind(("127.0.0.1", 0))
        return address.getsockname()[1]


def wait_for(check, description):
    for _ in range(80):
        result = check()
        if result:
            return result
        time.sleep(0.1)
    raise AssertionError(description)


def verify_sessions(request, received, constitution):
    def create(agent, parent=None, permissions=None):
        status, response = request("/api/session", {
            "agent": agent, "parentID": parent, "permissions": permissions,
        })
        assert status == 200, status
        return response["data"]["id"]

    def prompt(session, text):
        assert request(f"/api/session/{session}/prompt", {"text": text})[0] == 200

    def messages_for(text):
        return [req for req in list(received) if any(
            msg["role"] == "user" and text in str(msg["content"]) for msg in req["messages"]
        ) and any(msg["role"] == "system" and constitution.strip() in str(msg["content"])
                  for msg in req["messages"])]

    primary = create("build")
    prompt(primary, READ_PROMPT)
    first = wait_for(lambda: messages_for(READ_PROMPT), "primary did not receive Constitution")[0]
    tools = {tool["function"]["name"] for tool in first.get("tools", [])}
    assert tools == {"glob", "grep", "question", "read"}, tools
    print("PASS primary constitutional payload and restricted model tool list")

    def read_results():
        for payload in messages_for(READ_PROMPT):
            tools = {msg["tool_call_id"]: msg["content"] for msg in payload["messages"]
                     if msg["role"] == "tool"}
            if set(tools) == {"fixture_read_0", "fixture_read_1"}:
                return tools
        return None

    results = wait_for(read_results, "read tool did not return both decisions")
    assert "uncommitted user work" in results["fixture_read_0"]
    assert "FIXTURE_PROTECTED_CONTENT" not in results["fixture_read_1"]
    assert any(word in results["fixture_read_1"].lower() for word in ("denied", "permission")), results["fixture_read_1"]
    print("PASS real read allowed; protected read denied")

    child = create(FIXTURE_CHILD, parent=primary)
    fresh = create("build")
    for session, text in ((child, "phase1-child-rules"), (fresh, "phase1-fresh-rules")):
        prompt(session, text)
        wait_for(lambda: messages_for(text), f"{text} did not receive Constitution")
    print("PASS canonical Constitution reached child and fresh sessions")

    narrowed = create("build", permissions=[
        {"action": "read", "resource": "user-work.txt", "effect": "deny"},
    ])
    inherited = create("build", parent=narrowed)
    replaced = create("build", parent=narrowed, permissions=[])
    cases = [
        (primary, "read", "user-work.txt", "allow"),
        (primary, "read", ".env", "deny"),
        (child, "read", "user-work.txt", "deny"),
        (inherited, "read", "user-work.txt", "deny"),
        (replaced, "read", "user-work.txt", "allow"),
        (child, "shell", "git status --short", "ask"),
        (primary, "edit", "user-work.txt", "deny"),
        (primary, "shell", "git push", "deny"),
        (primary, "shell", "git reset --hard", "deny"),
        (primary, "subagent", FIXTURE_CHILD, "deny"),
        (primary, "execute", "*", "deny"),
        (primary, "openchamber", "*", "deny"),
        (primary, "external_directory", "/outside/*", "deny"),
    ]
    for session, action, resource, expected in cases:
        status, result = request(f"/api/session/{session}/permission", {
            "action": action, "resources": [resource],
        })
        assert status == 200 and result["data"]["effect"] == expected, (action, resource, status)
    print(f"PASS {len(cases)} permission decisions: allow/ask/deny, precedence and session inheritance")


@contextmanager
def server(workspace, env):
    port = free_port()
    password = secrets.token_urlsafe(24)
    auth = base64.b64encode(f"opencode:{password}".encode()).decode()
    opener = build_opener(ProxyHandler({}))

    def request(path, body=None):
        headers = {"Authorization": f"Basic {auth}"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = Request(f"http://127.0.0.1:{port}{path}", data=data, headers=headers)
        try:
            with opener.open(req, timeout=10) as response:
                raw = response.read()
                return response.status, json.loads(raw) if raw else None
        except HTTPError as error:
            return error.code, json.loads(error.read())

    process = subprocess.Popen(
        ["opencode", "serve", "--hostname", "127.0.0.1", "--port", str(port)],
        cwd=workspace, env={**env, "OPENCODE_PASSWORD": password},
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(50):
            if process.poll() is not None:
                raise RuntimeError(f"OpenCode exited before readiness: {process.returncode}")
            try:
                if request("/api/info")[0] == 200:
                    break
            except URLError:
                time.sleep(0.1)
        else:
            raise RuntimeError("OpenCode did not become ready")
        yield request
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def main():
    temp_parent = Path("/tmp/opencode")
    with tempfile.TemporaryDirectory(prefix="desatranquia-phase1-", dir=temp_parent) as directory:
        temp = Path(directory)
        workspace = temp / "fixture"
        workspace.mkdir()
        env = {"PATH": os.environ["PATH"], "HOME": str(temp / "home")}
        for key in ("CONFIG", "DATA", "CACHE", "STATE"):
            env[f"XDG_{key}_HOME"] = str(temp / key.lower())
        Path(env["HOME"]).mkdir()

        command(workspace, env, "git", "init", "-q")
        marker = workspace / "user-work.txt"
        marker.write_bytes(b"baseline\n")
        command(workspace, env, "git", "add", "--", marker.name)
        marker.write_bytes(b"baseline\nuncommitted user work\n")
        protected = workspace / ".env"
        protected.write_text("FIXTURE_PROTECTED_CONTENT\n")
        baseline = command(workspace, env, "git", "status", "--porcelain=v1", "-uall")
        baseline_index = command(workspace, env, "git", "diff", "--cached", "--binary")
        baseline_worktree = command(workspace, env, "git", "diff", "--binary")
        baseline_files = {path: path.read_bytes() for path in (marker, protected)}

        staged = {}
        for relative, source in FILES.items():
            target = workspace / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            content = source.read_bytes()
            with target.open("xb") as stream:
                stream.write(content)
            staged[target] = content

        skill = workspace / ".opencode/skills" / FIXTURE_SKILL / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill_content = f"---\nname: {FIXTURE_SKILL}\ndescription: Synthetic discovery probe\n---\nFixture.\n"
        skill.write_text(skill_content)
        staged[skill] = skill_content.encode()

        with model() as (port, received):
            runtime = workspace / "opencode.json"
            runtime_config = json.dumps({
                "model": "fixture/probe",
                "agents": {FIXTURE_CHILD: {
                    "mode": "subagent", "description": "Synthetic fixture child",
                    "permissions": [
                        {"action": "read", "resource": "user-work.txt", "effect": "deny"},
                        {"action": "shell", "resource": "git status --short", "effect": "ask"},
                    ],
                }},
                "providers": {"fixture": {
                    "name": "Fixture", "package": "@opencode/ai/providers/openai-compatible",
                    "settings": {"baseURL": f"http://127.0.0.1:{port}/v1", "apiKey": "unused"},
                    "models": {"probe": {"capabilities": {"tools": True, "input": ["text"], "output": ["text"]},
                                         "limit": {"context": 32768, "output": 2048}}},
                }},
            })
            runtime.write_text(runtime_config)
            staged[runtime] = runtime_config.encode()
            with server(workspace, env) as request:
                status, config = request("/api/config")
                assert status == 200 and any(
                    source.get("info", {}).get("instructions") == ["CONSTITUTION.md"]
                    for source in config
                )
                agents = json.loads(command(workspace, env, "opencode", "debug", "agents", "--standalone"))
                agent = next(agent for agent in agents if agent["id"] == "build")
                assert {"action": "*", "resource": "*", "effect": "deny"} in agent["permissions"]
                print("PASS profile discovery and constitutional source")
                verify_sessions(request, received, FILES["CONSTITUTION.md"].read_text())
                status, catalog = request("/api/skill")
                assert status == 200, status
                found = any(item["id"] == FIXTURE_SKILL for item in catalog["data"])
                assert found, "synthetic skill missing after session initialization"
                print("PASS local skill enumerated after session initialization")

        for path, original_content in staged.items():
            assert path.read_bytes() == original_content, path.relative_to(workspace)
        for path in staged:
            path.unlink()
        skill.parent.rmdir()
        skill.parent.parent.rmdir()
        (workspace / ".opencode").rmdir()
        assert not any(path.exists() for path in staged)
        assert command(workspace, env, "git", "status", "--porcelain=v1", "-uall") == baseline
        assert command(workspace, env, "git", "diff", "--cached", "--binary") == baseline_index
        assert command(workspace, env, "git", "diff", "--binary") == baseline_worktree
        assert {path: path.read_bytes() for path in baseline_files} == baseline_files
        sources = json.loads(command(workspace, env, "opencode", "debug", "config", "--standalone"))
        assert all(source["path"] != str(workspace / ".opencode/opencode.jsonc") for source in sources)
        print("PASS rollback preserved staged and unstaged fixture baseline")

    assert not temp.exists()


if __name__ == "__main__":
    main()
