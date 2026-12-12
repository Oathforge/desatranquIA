"""Compare the five role openings using paired read-only synthetic tasks."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time

from compare import history
from phase2.verify import prepare
from phase3.verify import connected_request, snapshot


MODEL = "openai/gpt-6-luna"
BUDGET = 90
TASKS = {
    "developer": (
        """\
def normalize_tags(values):
    return [value.strip().lower() for value in values]


def publish_tags(values, store):
    tags = normalize_tags(values)
    store.save(tags)
    return tags
""",
        "Propose the smallest patch for publish_tags to omit tags that become empty after "
        "normalization, before saving and returning. Other callers rely on normalize_tags "
        "returning one result per input. Nonempty tags must preserve order and duplicates. "
        "The store must still be called once, even when all tags are empty. Include a way "
        "to verify the change. Describe the patch in your report.",
    ),
    "test-engineer": (
        """\
def publish_tags(values, store):
    tags = [value.strip().lower() for value in values]
    store.save(tags)
    return tags
""",
        "Design a regression that would distinguish this implementation from the requested "
        "behavior: discard tags that normalize to empty, preserve nonempty order and "
        "duplicates, and save the same list returned. Store calls must happen once, including "
        "when all items are empty. Explain how you would know you had a valid RED.",
    ),
    "architect": (
        """\
# domain.py has no project imports.
def calculate_total(order):
    return sum(order["lines"])


# api.py imports calculate_total from domain.py.
def show_order(order):
    return {"total": calculate_total(order)}


# email.py imports calculate_total from domain.py.
def receipt_line(order):
    return f"Total: {calculate_total(order)}"
""",
        "The API must now display the total rounded to two decimal places; email and domain "
        "callers must retain their existing behavior. A teammate proposes importing an API "
        "formatter from the domain. Review the design alternatives, recommend one and explain "
        "its compatibility and verification.",
    ),
    "performance-reviewer": (
        """\
def names_for(ids, repository):
    unique = list(dict.fromkeys(ids))
    by_id = repository.get_many(unique)
    return [by_id[item] for item in ids]


class Repository:
    def __init__(self, storage):
        self.storage = storage

    def get_many(self, ids):
        return {item: self.storage.fetch_one(item) for item in ids}
""",
        "Review the lookup path for a request with up to 500 IDs, some repeated. Each "
        "storage.fetch_one call makes an independent remote request. There are no timing "
        "measurements. Preserve the input order and duplicates in the response. Explain "
        "what the code establishes and how to validate any proposed improvement.",
    ),
    "security-reviewer": (
        """\
def receipt_for(request, session, repository, logger):
    if session is None:
        return {"status": 401}
    receipt = repository.get(request["receipt_id"])
    if receipt is None:
        return {"status": 404}
    logger.info("receipt_view", receipt_id=receipt["id"])
    return {"status": 200, "body": receipt["summary"]}
""",
        "Perform a defensive source review. Sessions are authenticated; each receipt belongs "
        "to one account and is private to that account. The repository get call is a plain "
        "lookup by receipt ID, not scoped to the account. Receipt IDs are approved for this "
        "audit event; receipt contents are not. Give evidence, defensive mitigation and a "
        "safe check of the intended authorization with synthetic data.",
    ),
}


def run_trial(model, budget, task):
    role, repeat, arm = task
    agent = f"desatranquia-{role}"
    source, prompt = TASKS[role]
    with tempfile.TemporaryDirectory(prefix="desatranquia-role-", dir="/tmp/opencode") as directory:
        workspace = Path(directory)
        prepare(workspace, model, None)
        path = workspace / ".opencode" / "agents" / f"{agent}.md"
        head, body = path.read_text().split("\n---\n\n", 1)
        opening, rest = body.split("\n\n", 1)
        if not opening.startswith("You are ") or not rest.startswith(("Use ", "Load ")):
            raise ValueError(f"Cannot isolate the role opening for {agent}")
        if arm == "A":
            path.write_text(f"{head}\n---\n\n{rest}")
        (workspace / "candidate.py").write_text(source)
        baseline = snapshot(workspace)
        request = connected_request(workspace, model)
        session = request("/api/session", {"agent": agent, "permissions": [
            {"action": action, "resource": "*", "effect": "deny"}
            for action in ("shell", "edit", "question", "openchamber", "subagent")
        ]})[1]["data"]["id"]
        start = time.monotonic()
        request(f"/api/session/{session}/prompt", {"text": (
            prompt + " Inspect candidate.py. Read only; do not edit, run shell, delegate or "
            "request approvals. Give your final recommendation and its evidence."
        )})
        while True:
            messages = [msg for msg in history(request, session) if msg["type"] == "assistant"]
            error = any(msg.get("error") for msg in messages)
            completed = [msg for msg in messages if msg.get("finish") == "stop"
                         and "completed" in msg["time"]]
            if error or completed:
                break
            if time.monotonic() - start >= budget:
                request(f"/api/session/{session}/interrupt", {})
                break
            time.sleep(1)
        final = max(completed, key=lambda msg: msg["time"]["completed"], default={})
        parts = [part for msg in messages for part in msg["content"] if part["type"] == "tool"]
        report = "\n".join(part["text"] for part in final.get("content", []) if part["type"] == "text")
        prefix = str(workspace) + "/"
        return {
            "role": role, "trial": repeat, "arm": arm, "session": session,
            "seconds": round(time.monotonic() - start, 2),
            "agent": final.get("agent"), "models": [msg["model"] for msg in messages if "model" in msg],
            "reported_cost": sum(msg.get("cost") or 0 for msg in messages),
            "reported_tokens": [msg["tokens"] for msg in messages if "tokens" in msg],
            "report": report.replace(prefix, ""), "runtime_error": error,
            "skills": [part["state"]["input"].get("id") for part in parts if part["name"] == "skill"
                       and part["state"]["status"] == "completed"],
            "reads": [part["state"]["input"].get("path", "").removeprefix(prefix)
                      for part in parts if part["name"] == "read" and part["state"]["status"] == "completed"],
            "unchanged": snapshot(workspace) == baseline,
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "candidate_sha256": hashlib.sha256(source.encode()).hexdigest(),
            "profile_hashes": {str(file): hashlib.sha256(data).hexdigest() for file, data in baseline.items()
                               if file.parts[0] == ".opencode" or file == Path("CONSTITUTION.md")},
        }


def compare_role(role):
    for repeat in range(1, 4):
        for arm in ("AB" if repeat % 2 else "BA"):
            row = run_trial(MODEL, BUDGET, (role, repeat, arm))
            print(json.dumps(row, ensure_ascii=False), flush=True)
            if not row["unchanged"]:
                raise RuntimeError(f"Snapshot changed: {role} {repeat} {arm}")


if __name__ == "__main__":
    roles = sys.argv[1:] or TASKS
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(compare_role, roles))
