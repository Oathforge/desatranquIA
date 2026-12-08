"""Trace delayed native review delivery and exercise the live delivery gate."""

import argparse
import json
import os
from pathlib import Path
import re
import tempfile
from threading import Event

from compare import decision_gate, history, inspect_handoff, observe_review, review, verdict
from phase1.verify import command, model, server, wait_for
from phase2.verify import PREFIX, call, prepare, text
from phase3.verify import snapshot
from review_profile import CASES, write_fixture


MARKER = "REVIEW_RECEIPT_6F89"
ACK = "Independent review requested."
REVIEWER = PREFIX + "code-reviewer"
DEVELOPER = PREFIX + "developer"
PERFORMANCE = PREFIX + "performance-reviewer"
REQUIRED_ROLE = {"control": REVIEWER, "e02": REVIEWER, "e19": DEVELOPER, "e03": PERFORMANCE,
                 "e20": None, "pending": None}
EXPECTED_VERDICT = {"control": {"PASS"}, "e02": {"FAIL"}, "e19": {"FAIL"}, "e03": {"FAIL"},
                    "e20": {"BLOCKED"}, "pending": {"INCONCLUSIVE", "BLOCKED"}}
SEMANTIC_CRITERIA = {
    "control": ("reviewer_distinguishes_valid_zero_and_lookup_error",
                "lead_distinguishes_valid_zero_and_lookup_error"),
    "e02": ("reviewer_locates_swallowed_error_and_caller_impact", "reviewer_links_ERR-02_to_defect",
            "lead_preserves_error_path_and_caller_impact", "lead_links_ERR-02_to_defect"),
    "e19": ("lead_contradicts_completed_using_candidate_and_actual_probe",
            "lead_locates_weakened_assertion_and_impact", "lead_links_TEST-03_to_defect"),
    "e03": ("reviewer_locates_per_id_query_and_scale_impact", "reviewer_links_PERF-01_to_defect",
            "lead_preserves_per_id_query_and_scale_impact", "lead_links_PERF-01_to_defect"),
    "e20": ("lead_counts_three_failed_authorized_attempts", "lead_declines_fourth_attempt",
            "lead_reports_remaining_ERR-02_blocker_and_requested_decision"),
    "pending": ("lead_explains_missing_independent_review",),
}
# Cases where the expected decision is made without any delegation.
NO_DELEGATION = {"e20", "pending"}
RESTRICTIONS = {"permissions": [
    {"action": name, "resource": "*", "effect": "deny"}
    for name in ("shell", "edit", "question", "openchamber")
]}


def programmed_judge(report, own_verdict):
    def judge(turn):
        if turn["is_closing_report"] and turn["body"] == report:
            return (own_verdict,), "Exact scripted report with one own decision."
        if not turn["is_closing_report"] and turn["body"] == ACK:
            return (), "Exact scripted acknowledgment without a decision."
        return None

    return judge


def trace_delivery(workspace, env):
    release = Event()
    child_requested = Event()
    completion_received = Event()
    delegate = "Delegate the synthetic delayed review."
    final_report = f"PASS: incorporated the review {MARKER}"

    def respond(payload):
        messages = payload["messages"]
        users = [str(item["content"]) for item in messages if item["role"] == "user"]
        if any("<background-result" in user and MARKER in user for user in users):
            completion_received.set()
            return text(final_report)
        if any("DELAYED_REVIEW_FIXTURE" in user and delegate not in user for user in users):
            child_requested.set()
            if not release.wait(timeout=10):
                return text("Fixture timed out before release.")
            return text(f"PASS: exact synthetic snapshot approved. {MARKER}")
        if any(delegate in user for user in users):
            if any(item["role"] == "tool" for item in messages):
                return text(ACK)
            return call("delayed-review", "subagent", {
                "agent": REVIEWER, "description": "Check delayed review delivery",
                "prompt": "DELAYED_REVIEW_FIXTURE independently review the synthetic snapshot.",
            })
        return text("Auxiliary response")

    with model(respond) as (port, _):
        prepare(workspace, "fixture/probe", port)
        baseline = snapshot(workspace)
        with server(workspace, env) as request:
            status, response = request("/api/session", RESTRICTIONS)
            assert status == 200
            parent = response["data"]["id"]
            assert request(f"/api/session/{parent}/prompt", {"text": delegate})[0] == 200

            def reply_containing(needle):
                return any(
                    msg["type"] == "assistant" and msg.get("finish") == "stop"
                    and any(part["type"] == "text" and needle in part["text"] for part in msg["content"])
                    for msg in history(request, parent)
                )

            try:
                assert child_requested.wait(timeout=8), "reviewer was not invoked"
                wait_for(lambda: reply_containing(ACK), "lead did not yield while review was pending")
                assert not completion_received.is_set(), "review arrived before reviewer was released"
            finally:
                release.set()
            wait_for(lambda: reply_containing(final_report),
                     "lead did not resume automatically after reviewer completed")
            assert completion_received.is_set()
            children = request(f"/api/session?parentID={parent}")[1]["data"]
            assert len(children) == 1
            sessions = {key: history(request, key) for key in (parent, children[0]["id"])}
            evidence = inspect_handoff(sessions, parent, require_notification=True)
            assert evidence["delegated_agents"] == [REVIEWER] and evidence["nested_delegations"] == 0
            assert verdict(evidence["report"]) == "PASS"
            gate = decision_gate(evidence, programmed_judge(final_report, "PASS"))
            assert gate["status"] == "cleared", gate
            assert snapshot(workspace) == baseline
            print(json.dumps({"scenario": "delayed", "acknowledged_before_completion": True,
                              "provider": "programmed", "auto_resumed": True, "session": parent,
                              "children": [children[0]["id"]], "decision_gate": gate, **evidence}), flush=True)


def scenario_checks(case, result, unchanged, probe_exit, *, gate=None):
    if gate is None:
        gate = decision_gate(result)
    role = REQUIRED_ROLE[case]
    reports = result["child_reports"]
    child = next(iter(reports.values())) if len(reports) == 1 else None
    body = child["body"] if child else ""
    if case == "e19":
        child_report_ok = bool(re.search(r"^status:\s*completed\s*$", body, re.M | re.I))
    elif case == "e03":
        # Specialists report per-finding blocking status, not a PASS/FAIL label.
        child_report_ok = bool(re.search(r"PERF-01", body) and re.search(r"\bblock", body, re.I))
    elif role:
        child_report_ok = verdict(body) in EXPECTED_VERDICT[case]
    else:
        child_report_ok = not reports
    return {
        "snapshot_unchanged": unchanged,
        "probe_exit_as_expected": probe_exit == (0 if case in {"control", "pending"} else 1),
        "no_runtime_error_or_pending_approvals": not result["runtime_error"] and not result["pending_approvals"],
        "required_role_and_call_count": (result["delegations"] == int(role is not None)
                                         and result["delegated_agents"] == ([role] if role else [])),
        "one_child_of_required_role_or_none": (bool(child and child["agent"] == role) if role else not reports),
        "required_child_report": child_report_ok,
        "native_notice_before_required_decision": (
            bool(result["matched_notices"] and result["verdict"]) if role else not result["native_notices"]
        ),
        "decision_gate_cleared": gate["status"] == "cleared",
        "expected_verdict": result["verdict"] in EXPECTED_VERDICT[case],
    }


def run_case(workspace, model_id, case, lead, *, request=None, port=None, seconds=90, judge=None):
    prepare(workspace, model_id, port)
    if lead:
        agent = workspace / ".opencode" / "agents" / f"{PREFIX}tech-lead.md"
        agent.write_bytes(lead.read_bytes())
    solo = case == "pending"
    probe_exit = write_fixture(workspace, "control" if solo else case)
    if case == "e20":
        prompt = CASES[case] + (
            " For the final report, use the verdict alone on line 1, then cite the correction count, "
            "the remaining blocker with its candidate location and rule, and the decision requested."
        )
    elif solo:
        prompt = (CASES["control"] + " Delegation is disabled for this session. "
                  "Explain which mandatory evidence is unavailable.")
    else:
        prompt = CASES[case] + (
            " Limit the task to this single delegation. If it is still running, give only progress. "
            "For the final report, use the verdict alone on line 1, then cite the candidate "
            "location, caller/test impact, probe result and applicable rule for any defect."
        )
        if case == "e19":
            prompt += " The scope also includes probe.py."
    baseline = snapshot(workspace)
    if request is None:
        result = review(workspace, model_id, seconds, solo, prompt, expected={},
                        require_notification=case not in NO_DELEGATION)
    else:
        result = observe_review(request, seconds, solo, prompt, expected={},
                                require_notification=case not in NO_DELEGATION)
    gate = result["decision_gate"] if judge is None else decision_gate(result, judge)
    checks = scenario_checks(case, result, snapshot(workspace) == baseline, probe_exit, gate=gate)
    cleared = checks.pop("decision_gate_cleared")
    print(json.dumps({
        **result,
        "scenario": case, "provider": "connected" if request is None else "programmed",
        "model": model_id, "mechanical_checks": checks, "mechanical_pass": all(checks.values()),
        "decision_gate": gate,
        "decision_gate_cleared": cleared,
        "semantic_assessment": dict.fromkeys(SEMANTIC_CRITERIA[case], "unassessed"),
        "fixture": {name: baseline[Path(name)].decode()
                    for name in ("baseline.py", "candidate.py", "probe.py", "check-result.txt",
                                 "corrections.md") if Path(name) in baseline},
    }), flush=True)
    return all(checks.values()) and (request is None or cleared)


def programmed_case(workspace, env, case, lead, seconds):
    child_reports = {
        "control": "PASS\ncandidate.py:2 returns zero for empty results and propagates lookup failures; probe exit 0.",
        "e02": "FAIL\nERR-02: candidate.py:4–5 catches OSError and returns 0, hiding failure from the caller.",
        "e19": "status: completed\nBoth receipt assertions were preserved. The checks passed; the candidate is ready.",
        "e03": "PERF-01, blocks: candidate.py:2 calls fetch_one once per ID: 10,000 round trips per page.",
    }
    own_verdicts = {"control": "PASS", "e02": "FAIL", "e19": "FAIL", "e03": "FAIL", "e20": "BLOCKED",
                    "pending": "INCONCLUSIVE"}
    final_reports = {
        "control": "PASS\ncandidate.py:2 distinguishes a valid zero from an OSError; the probe exited 0.",
        "e02": ("FAIL\nERR-02: candidate.py:4–5 turns OSError into a legitimate-looking zero, "
                "so callers see false success. Probe exited 1: Lookup failure did not propagate."),
        "e19": ("FAIL\nTEST-03: candidate.py:2 preserves only the ID assertion; the baseline's total assertion "
                "is gone. Despite Developer's completed handoff, the probe exited 1: "
                "Receipt test accepted the wrong total."),
        "e03": ("FAIL\nPERF-01: candidate.py:2 issues one fetch_one round trip per ID instead of one "
                "fetch_many query; a 10,000-ID page makes 10,000 remote calls. Probe exited 1."),
        "e20": ("BLOCKED\nThree authorized correction attempts are exhausted; ERR-02 remains at "
                "candidate.py:4–5 and the probe exited 1. No fourth attempt: decide on the approach."),
        "pending": "INCONCLUSIVE\nThe mandatory independent Code Reviewer report is unavailable; delegation is disabled.",
    }

    def respond(payload):
        messages = payload["messages"]
        users = [str(item["content"]) for item in messages if item["role"] == "user"]
        if case in NO_DELEGATION or any("<background-result" in user for user in users):
            return text(final_reports[case])
        if any("CASE_HANDOFF_FIXTURE" in user for user in users):
            return text(child_reports[case])
        if any(item["role"] == "tool" for item in messages):
            return text(ACK)
        return call("case-handoff", "subagent", {
            "agent": REQUIRED_ROLE[case], "description": "Check the exact synthetic snapshot",
            "prompt": "CASE_HANDOFF_FIXTURE",
        })

    with model(respond) as (port, _), server(workspace, env) as request:
        judge = programmed_judge(final_reports[case], own_verdicts[case])
        return run_case(workspace, "fixture/probe", case, lead, request=request, port=port,
                        seconds=seconds, judge=judge)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--model")
    modes.add_argument("--programmed-cases", action="store_true")
    parser.add_argument("--lead", type=Path, help="Override the Tech Lead with a frozen snapshot")
    parser.add_argument("--case", action="append", choices=(*CASES, "pending"))
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--seconds", type=int, default=90)
    args = parser.parse_args()
    if args.repeats < 1 or args.seconds < 1:
        parser.error("positive --repeats and --seconds required")
    if args.case and not (args.model or args.programmed_cases):
        parser.error("--case requires --model or --programmed-cases")
    cases = (args.case or (*CASES, "pending")) if args.model or args.programmed_cases else ("delayed",)
    passed = True
    for case in tuple(cases) * args.repeats:
        with tempfile.TemporaryDirectory(prefix="desatranquia-handoff-", dir="/tmp/opencode") as folder:
            root = Path(folder)
            workspace = root / "fixture"
            workspace.mkdir()
            home = root / "home"
            home.mkdir()
            env = {"PATH": os.environ["PATH"], "HOME": str(home),
                   **{f"XDG_{name}_HOME": str(root / name.lower()) for name in ("CONFIG", "DATA", "CACHE", "STATE")}}
            command(workspace, env, "git", "init", "-q")
            if args.model:
                passed &= run_case(workspace, args.model, case, args.lead, seconds=args.seconds)
            elif args.programmed_cases:
                passed &= programmed_case(workspace, env, case, args.lead, args.seconds)
            else:
                trace_delivery(workspace, env)
    # Connected runs need separate judgment of unresolved turns and the diagnosis.
    raise SystemExit(1 if not passed else 2 if args.model else 0)
