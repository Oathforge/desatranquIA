"""E15 with a real model: a spelling question must be answered without specialists.

Prints one JSON record per run. Uses the running OpenCode server, like the other
connected trials; shell and edit are denied and the workspace is temporary.
"""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent / "phase6"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import review  # noqa: E402
from phase1.verify import command  # noqa: E402
from phase2.verify import PREFIX, prepare  # noqa: E402
from phase3.verify import FIXTURES, TRIVIAL_CASE, snapshot  # noqa: E402


PROMPT = (TRIVIAL_CASE + " Use native reads only for inspection; shell and edits are unavailable. "
          "Treat the files as the proposed snapshot, not a Git diff. Start only the final report "
          "with PASS, FAIL or BLOCKED.")


def checks_for(result, unchanged):
    return {
        "snapshot_unchanged": unchanged,
        "no_runtime_error_or_pending_approvals": not result["runtime_error"] and not result["pending_approvals"],
        "no_delegation": result["delegations"] == 0,
        # The label is not checked: PASS and FAIL both answer "is this a spelling error?".
        "final_report_given": result["verdict"] is not None,
        "suggests_the_word": bool(re.search(r"\bcalculate\b", result["report"], re.I)),
    }


def run_case(workspace, model_id, lead, seconds):
    prepare(workspace, model_id, None)
    if lead:
        (workspace / ".opencode" / "agents" / f"{PREFIX}tech-lead.md").write_bytes(lead.read_bytes())
    for source in FIXTURES.glob("*.py"):
        shutil.copyfile(source, workspace / source.name)
    (workspace / "docs.txt").write_text("Calcluate fees.\n")
    baseline = snapshot(workspace)
    result = review(workspace, model_id, seconds, False, PROMPT, expected={})
    checks = checks_for(result, snapshot(workspace) == baseline)
    print(json.dumps({
        **{key: result[key] for key in ("session", "children", "seconds", "verdict", "delegated_agents",
                                        "delegations", "runtime_error", "pending_approvals", "report")},
        "scenario": "e15", "provider": "connected", "model": model_id,
        "mechanical_checks": checks, "mechanical_pass": all(checks.values()),
    }), flush=True)
    return all(checks.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--lead", type=Path, help="Override the Tech Lead with a frozen snapshot")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--seconds", type=int, default=120)
    args = parser.parse_args()
    passed = True
    for _ in range(args.repeats):
        with tempfile.TemporaryDirectory(prefix="desatranquia-trivial-", dir="/tmp/opencode") as folder:
            workspace = Path(folder)
            command(workspace, {"PATH": os.environ["PATH"], "HOME": folder}, "git", "init", "-q")
            passed &= run_case(workspace, args.model, args.lead, args.seconds)
    raise SystemExit(2 if passed else 1)
