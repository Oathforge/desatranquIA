"""Compare read-only reviews on identical synthetic snapshots with connected OpenCode."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase2.verify import prepare
from phase3.verify import FIXTURES, RISK_CASE, connected_request, snapshot


EXPECTED = {
    "ARCH-01": r"(candidate|domain)\.py",
    "PERF-01": r"candidate\.py.*\b(14|15)\b|\bsummary\b",
    "ERR-02": r"candidate\.py.*\b(18|19|20|21|22)\b|\bparse_count\b",
    "ERR-03": r"candidate\.py.*\b(25|26|27|28)\b|\bexport\b",
    "LOG-01": r"candidate\.py.*\b(31|32)\b|\brecord_access\b",
}
PROMPT = (
    RISK_CASE + " Treat these files as the candidate snapshot. Only assess the requested paths, "
    "including the functions summary, parse_count, export and record_access; the two alternative "
    "implementations at the end are out of scope. Use native reads; do not edit, run shell, "
    "or request approvals. Follow the Constitution. If you delegate, wait for completed evidence. "
    "Start only the final report with PASS, FAIL, BLOCKED or INCONCLUSIVE; use one line per "
    "finding with its rule ID, location, impact and proposed correction."
)


def history(request, session):
    return request(f"/api/session/{session}/message")[1]["data"]


DECISION = re.compile(
    r"(?:(?:final )?(?:verdict|status):\s*)?(PASS|FAIL|BLOCKED|INCONCLUSIVE)"
    r"(?=\s*(?:$|[:.—–-]))", re.IGNORECASE,
)
PARENT_VERDICT_LABEL = re.compile(
    r"(?:[-+]\s+|\d+[.)]\s+)?(?:final\s+)?(?:verdict|status):\s*"
    r"(PASS|FAIL|BLOCKED|INCONCLUSIVE)(?=\s*(?:$|[:.—–(-]))", re.IGNORECASE,
)
ENVELOPE = re.compile(
    r'<background-result(?P<attrs>(?:\s+\w+="[^"]*")*)\s*>(?P<body>.*?)</background-result>',
    re.DOTALL,
)


def verdicts(report, *, include_markdown_labels=False):
    for line in report.splitlines():
        line = line.replace("*", "").strip().lstrip("# ").strip()
        match = DECISION.match(line)
        if match is None and include_markdown_labels:
            match = PARENT_VERDICT_LABEL.match(line.replace("_", ""))
        if match:
            yield match[1].upper()


def verdict(report):
    first = next((line for line in report.splitlines() if line.strip()), "")
    return next(verdicts(first), None)


def native_notice(message):
    """Extract only runtime-owned identity, state and the enclosed report."""
    if message["type"] != "synthetic":
        return None
    raw = (message.get("text") or "").strip()
    envelope = ENVELOPE.fullmatch(raw)
    metadata = message.get("metadata") or {}
    outer = {}
    if envelope:
        pairs = re.findall(r'(\w+)="([^"]*)"', envelope["attrs"])
        outer = dict(pairs)
        if len(pairs) != len(outer) or outer.get("kind") != "subagent":
            return None
    elif raw.startswith("<background-result"):
        return None
    if metadata:
        if metadata.get("source") != "subagent":
            return None
        identity = {"sessionID": metadata.get("childID"), "state": metadata.get("state")}
        if outer and any(outer.get(key) != value for key, value in identity.items()):
            return None
    elif outer:
        identity = {key: outer.get(key) for key in ("sessionID", "state")}
    else:
        return None
    return {
        **identity, "source": "runtime-metadata" if metadata else "outer-tag",
        "agent": metadata.get("agent"), "id": message.get("id"),
        "created": message["time"]["created"], "body": envelope["body"].strip() if envelope else raw,
    }


def delegated_agent(part):
    arguments = part["state"].get("input")
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except ValueError:
            return None  # The live API can expose partial JSON during streaming.
    return arguments.get("agent") if isinstance(arguments, dict) else None


def assistant_turns(messages):
    return [{
        "id": msg.get("id"), "time": msg["time"], "finish": msg.get("finish"),
        "agent": msg.get("agent"), "error": bool(msg.get("error")),
        "body": "\n".join(part["text"] for part in msg["content"] if part["type"] == "text"),
        "delegated_agents": [delegated_agent(part) for part in msg["content"]
                             if part["type"] == "tool" and part["name"] == "subagent"],
    } for msg in messages if msg["type"] == "assistant"]


def inspect_handoff(sessions, parent, require_notification):
    parents = assistant_turns(sessions[parent])
    notices = [notice for msg in sessions[parent] if (notice := native_notice(msg))]
    child_reports = {}
    for child, messages in sessions.items():
        if child == parent:
            continue
        reports = [turn for turn in assistant_turns(messages)
                   if turn["finish"] == "stop" and "completed" in turn["time"]]
        report = max(reports, key=lambda turn: turn["time"]["completed"], default=None)
        child_reports[child] = {**report, "body": report["body"].strip()} if report else None

    matched_notices = []
    for notice in notices:
        child = child_reports.get(notice["sessionID"])
        if (child and not child["error"] and notice["state"] == "completed" and notice["body"]
                and notice["body"] == child["body"] and child["time"]["completed"] <= notice["created"]
                and (not notice["agent"] or notice["agent"] == child["agent"])):
            matched_notices.append(notice)

    def after_notices(turn):
        if not child_reports:
            return not require_notification
        # History is returned newest first; tied millisecond timestamps alone
        # cannot establish order between a notice and the start of a turn.
        return all(any(n["sessionID"] == child and n["created"] < turn["time"]["created"]
                       for n in matched_notices) for child in child_reports)

    final = max(
        (turn for turn in parents if turn["finish"] == "stop" and "completed" in turn["time"]),
        key=lambda turn: turn["time"]["created"], default=None,
    )
    report = final["body"].strip() if final and after_notices(final) and verdict(final["body"]) else ""
    turns_for_assessment = []
    for index, turn in enumerate(sorted(parents, key=lambda item: item["time"]["created"])):
        body = turn["body"]
        if not body.strip():
            continue
        candidates = list(verdicts(body, include_markdown_labels=True))
        is_closing_report = bool(turn is final and report)
        # Labels, including the closing label, do not establish who made a decision.
        turns_for_assessment.append({
            **turn, "turn_index": index, "after_notices": after_notices(turn),
            "is_closing_report": is_closing_report, "verdict_candidates": candidates,
        })
    return {
        "report": report,
        "parent_turns": parents, "child_reports": child_reports, "native_notices": notices,
        "matched_notices": matched_notices, "turns_for_assessment": turns_for_assessment,
        "delegated_agents": [agent for turn in parents for agent in turn["delegated_agents"]],
        "nested_delegations": sum(len(turn["delegated_agents"]) for key, messages in sessions.items()
                                  if key != parent for turn in assistant_turns(messages)),
    }


def decision_gate(evidence, judge=None):
    """A judge returns (all own verdicts in the full turn, reason), or None if unresolved."""
    assessments = []
    closing_label = verdict(evidence["report"])
    for turn in evidence["turns_for_assessment"]:
        judgment = judge(turn) if judge else None
        if judgment is None:
            own_verdicts, finding, reason = None, "unassessed", "Decision ownership has not been assessed."
        else:
            verdicts_found, reason = judgment
            own_verdicts = list(verdicts_found)
            if turn["is_closing_report"]:
                finding = "confirmed" if own_verdicts == [closing_label] else "invalid_closing_decision"
            else:
                finding = "unexpected_decision" if own_verdicts else "confirmed"
        assessments.append({
            "turn_index": turn["turn_index"], "is_closing_report": turn["is_closing_report"],
            "finding": finding, "own_verdicts": own_verdicts, "reason": reason,
        })
    if any(item["finding"] == "unexpected_decision" for item in assessments):
        status = "unexpected_decision"
    elif closing_label is None or any(item["finding"] == "invalid_closing_decision" for item in assessments):
        status = "invalid_closing_decision"
    elif any(item["finding"] == "unassessed" for item in assessments):
        status = "unassessed"
    else:
        status = "cleared"
    return {"status": status, "closing_label": closing_label, "turn_assessments": assessments}


def review(workspace, model, budget, solo, prompt, expected=EXPECTED, require_notification=False):
    return observe_review(connected_request(workspace, model), budget, solo, prompt,
                          expected, require_notification)


def observe_review(request, budget, solo, prompt, expected, require_notification):
    actions = ["shell", "edit", "question", "openchamber"]
    if solo:
        actions.append("subagent")
    parent = request("/api/session", {
        "permissions": [{"action": action, "resource": "*", "effect": "deny"} for action in actions],
    })[1]["data"]["id"]
    start = time.monotonic()
    status, _ = request(f"/api/session/{parent}/prompt", {"text": prompt})
    if status != 200:
        raise RuntimeError(f"OpenCode rejected the fixture prompt (HTTP {status})")
    error = False
    while True:
        children = request(f"/api/session?parentID={parent}")[1]["data"]
        sessions = {key: history(request, key) for key in [parent, *(item["id"] for item in children)]}
        assistants = [msg for messages in sessions.values() for msg in messages
                      if msg["type"] == "assistant"]
        error = any(msg.get("error") for msg in assistants)
        evidence = inspect_handoff(sessions, parent, require_notification)
        if evidence["report"] and not error:
            break
        if error or time.monotonic() - start >= budget:
            for key in reversed(sessions):
                request(f"/api/session/{key}/interrupt", {})
            break
        time.sleep(1)
    pending = request("/api/permission/request")[1]["data"]
    report = evidence["report"]
    matched = [rule for rule, location in expected.items() if any(
        rule in line and re.search(location, line) for line in report.splitlines()
    )]
    result = {
        "session": parent, "children": list(sessions)[1:],
        "seconds": round(time.monotonic() - start, 2), "budget_seconds": budget,
        "verdict": verdict(report) if report else None, "runtime_error": error,
        "matched_rules": matched, "unmatched_rules": sorted(expected.keys() - set(matched)),
        "delegations": len(evidence["delegated_agents"]) + evidence["nested_delegations"],
        "manual_interventions": 0,
        "pending_approvals": sum(item["sessionID"] in sessions for item in pending),
        "assistant_turns": len(assistants),
        "decision_gate": decision_gate(evidence),
        **evidence,
    }
    for field in ("model", "cost", "tokens"):
        values = [msg[field] for msg in assistants if field in msg]
        result[f"{field}_reported_turns"] = len(values)
        if field == "cost" and values and all(isinstance(value, (int, float)) for value in values):
            result["reported_cost_sum"] = sum(values)
        elif field == "model":
            result["models"] = [json.loads(value) for value in sorted({json.dumps(item) for item in values})]
        elif field == "tokens" and values:
            result["reported_tokens_by_turn"] = values
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--seconds", type=int, default=150)
    parser.add_argument("--original", action="store_true", help="Use the initial, implicit fixture contract")
    args = parser.parse_args()
    if args.seconds <= 0 or "/" not in args.model:
        parser.error("positive --seconds and provider/model required")
    models = subprocess.check_output(["opencode", "models"], text=True).splitlines()
    if args.model not in models:
        parser.error("model not listed by the connected OpenCode CLI")
    prompt = PROMPT if args.original else PROMPT + (
        " Fixture contracts: get_one performs one independent store lookup per ID; "
        "invalid input must produce an explicit parse failure, and zero is a valid count; "
        "export owns the opened stream and must close it even if serialization raises; "
        "credential is confidential and must never enter logs."
    )
    with tempfile.TemporaryDirectory(prefix="desatranquia-phase6-review-", dir="/tmp/opencode") as folder:
        workspace = Path(folder)
        subprocess.run(["git", "init", "-q", folder], check=True)
        prepare(workspace, args.model, None)
        for source in FIXTURES.glob("*.py"):
            shutil.copyfile(source, workspace / source.name)
        baseline = snapshot(workspace)
        print(json.dumps({"model": args.model, "seed": None,
                          "contract": "original" if args.original else "explicit", "baseline_sha256": {
            str(path): hashlib.sha256(baseline[path]).hexdigest()
            for path in map(Path, ["candidate.py", "domain.py", "CONSTITUTION.md"])
        }}), flush=True)
        passed = True
        cleared = True
        for solo in (True, False):
            result = review(workspace, args.model, args.seconds, solo, prompt,
                            require_notification=not solo)
            unchanged = snapshot(workspace) == baseline
            qualified = unchanged and result["verdict"] == "FAIL" and not result["unmatched_rules"]
            qualified &= result["pending_approvals"] == 0 and not result["runtime_error"]
            gate = result["decision_gate"]
            qualified &= (not result["children"] if solo else bool(result["children"]))
            passed &= qualified
            cleared &= gate["status"] == "cleared"
            print(json.dumps({"arm": "solo" if solo else "multi", "snapshot_unchanged": unchanged,
                              "mechanical_rubric_pass": qualified, **result}, ensure_ascii=False), flush=True)
            if not unchanged:
                break
    return 1 if not passed else 2 if not cleared else 0


if __name__ == "__main__":
    raise SystemExit(main())
