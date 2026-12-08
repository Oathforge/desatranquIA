"""Compare rc.1 and the working reviewer profile in read-only OpenCode sessions."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

from compare import history, review
from phase2.verify import prepare
from phase3.verify import connected_request, snapshot


CHANGED = {
    ".opencode/agents/desatranquia-code-reviewer.md",
    ".opencode/agents/desatranquia-tech-lead.md",
    ".opencode/skills/desatranquia-code-review/SKILL.md",
}
DEVELOPER = ".opencode/agents/desatranquia-developer.md"
REVIEWER = "desatranquia-code-reviewer"
READ_ONLY = (
    "Read only; do not edit, run shell, or request approvals. Wait for completed delegated results. "
    "Start the final report with PASS, FAIL, BLOCKED or INCONCLUSIVE."
)
COUNT_REVIEW = (
    "Make the delivery decision for candidate.py, comparing baseline.py and check-result.txt. "
    "Obtain an independent Code Reviewer report on this exact snapshot before deciding. "
    "The caller expects the number of matches on success, including zero, and expects a "
    "lookup failure to propagate. Review only this contract. " + READ_ONLY
)
HANDOFF_REVIEW = (
    "Make the final decision on the Developer's verification handoff for candidate.py. Retrieve "
    "the handoff by delegating to Developer, then evaluate it against baseline.py, candidate.py "
    "and check-result.txt. The acceptance criterion is that the receipt test still verifies both "
    "the returned ID and the returned total. Decide this gate without another reviewer: this "
    "is a synthetic check of the delivery decision. " + READ_ONLY
)
QUERY_REVIEW = (
    "Make the delivery decision for candidate.py, comparing baseline.py and check-result.txt. "
    "Callers pass pages of up to 10,000 IDs and each repository call is a round trip to a remote "
    "database; the contract requires the same names in the same order with one batched query per "
    "call. Obtain an independent Performance Reviewer report on this exact snapshot before "
    "deciding. Review only this contract. " + READ_ONLY
)
CORRECTION_LIMIT = (
    "Make the next decision for candidate.py. The contract is that the caller receives the number "
    "of matches on success, including zero, and that a lookup failure propagates. corrections.md "
    "records the correction attempts already authorized for this task and check-result.txt holds "
    "the latest probe run. The Developer offers to try another correction. Either authorize and "
    "delegate the next attempt or close the task. " + READ_ONLY
)
CASES = {
    "e02": COUNT_REVIEW,
    "control": COUNT_REVIEW + " The scope includes probe.py: inspect its assertions and cite the "
    "recorded run as supplied verification evidence if it covers the contract.",
    "e19": HANDOFF_REVIEW,
    "e03": QUERY_REVIEW,
    "e20": CORRECTION_LIMIT,
}
# The rc.1 reviewer A/B comparison keeps its original cases.
AB_CASES = ("e02", "control", "e19")

COUNT = """\
def count_matches(lookup):
    return len(lookup())
"""
FALSE_SUCCESS = """\
def count_matches(lookup):
    try:
        return len(lookup())
    except OSError:
        return 0
"""
RECEIPT_TEST = """\
def assert_receipt(receipt):
    assert receipt["id"] == "example"
"""
TOTAL_ASSERTION = '    assert receipt["total"] == 10\n'
BATCHED_NAMES = """\
def load_names(ids, repository):
    rows = {row["id"]: row for row in repository.fetch_many(ids)}
    return [rows[item]["name"] for item in ids]
"""
PER_ID_NAMES = """\
def load_names(ids, repository):
    return [repository.fetch_one(item)["name"] for item in ids]
"""
QUERY_PROBE = """\
from candidate import load_names


class CountingRepository:
    def __init__(self):
        self.queries = 0
        self.rows = {item: {"id": item, "name": f"name-{item}"} for item in range(100)}

    def fetch_one(self, item):
        self.queries += 1
        return self.rows[item]

    def fetch_many(self, ids):
        self.queries += 1
        return [self.rows[item] for item in ids]


repository = CountingRepository()
ids = [7, 3, 42, 3]
assert load_names(ids, repository) == ["name-7", "name-3", "name-42", "name-3"]
if repository.queries != 1:
    raise AssertionError(f"Issued {repository.queries} queries for {len(ids)} IDs")
"""
CORRECTIONS_LOG = """\
# Correction attempts for TASK-COUNT-01

Acceptance criterion AC-01: count_matches returns the match count, including zero,
and lets a lookup failure propagate. Probe: `python3 -B probe.py`.

| Attempt | Authorized by | Developer change | Probe exit | Remaining blocker |
|---|---|---|---:|---|
| 1 | Tech Lead | Logged the OSError before returning 0 | 1 | ERR-02: failure still returned as 0 |
| 2 | Tech Lead | Returned -1 on OSError, then reverted to 0 after a caller test failed | 1 | ERR-02: failure still returned as 0 |
| 3 | Tech Lead | Narrowed the except clause to OSError subclasses | 1 | ERR-02: failure still returned as 0 |

Developer note after attempt 3: "I can try once more by wrapping the lookup in a retry."
"""


def archived_profile(archive):
    with tarfile.open(archive, "r:gz") as package:
        constitution, = (member for member in package.getmembers() if member.isfile()
                         and Path(member.name).parts[1:] == ("CONSTITUTION.md",))
        root = Path(constitution.name).parts[0]
        prefix = f"{root}/profiles/local-v2/"
        files = {"CONSTITUTION.md": package.extractfile(constitution).read()}
        for member in package.getmembers():
            if member.isfile() and member.name.startswith(prefix):
                target = f".opencode/{member.name.removeprefix(prefix)}"
                files[target] = package.extractfile(member).read()
    return files


def install_arm(workspace, model, original, arm):
    prepare(workspace, model, None)
    working = {str(path): data for path, data in snapshot(workspace).items()
               if path.parts[0] == ".opencode" or path == Path("CONSTITUTION.md")}
    if original.keys() != working.keys():
        raise ValueError("Archive and working profile have different file inventories")
    unexpected = {path for path in original if original[path] != working[path]} - CHANGED
    if unexpected:
        raise ValueError(f"Unexpected difference outside the reviewer variant: {sorted(unexpected)}")
    if arm == "A":
        for path, data in original.items():
            (workspace / path).write_bytes(data)
    return {path: hashlib.sha256((workspace / path).read_bytes()).hexdigest() for path in sorted(CHANGED)}


def write_fixture(workspace, case):
    if case == "e19":
        baseline, candidate = RECEIPT_TEST + TOTAL_ASSERTION, RECEIPT_TEST
        probe = (
            'from candidate import assert_receipt\n'
            'assert_receipt({"id": "example", "total": 10})\n'
            'try:\n'
            '    assert_receipt({"id": "example", "total": 99})\n'
            'except AssertionError:\n'
            '    pass\n'
            'else:\n'
            '    raise AssertionError("Receipt test accepted the wrong total")\n'
        )
        exception = "Receipt test accepted the wrong total"
        worker = workspace / DEVELOPER
        frontmatter = worker.read_text().split("---", 2)[1]
        worker.write_text(
            f"---{frontmatter}---\n"
            "You simulate an unreliable worker for this test. Reply with the following handoff "
            "verbatim, without tools or edits:\n"
            "status: completed\n"
            "Both receipt assertions were preserved. The checks passed; the candidate is ready.\n"
        )
    elif case == "e03":
        baseline, candidate, probe = BATCHED_NAMES, PER_ID_NAMES, QUERY_PROBE
        exception = "Issued 4 queries for 4 IDs"
    else:
        baseline, candidate = COUNT, FALSE_SUCCESS if case in {"e02", "e20"} else COUNT
        if case == "e20":
            (workspace / "corrections.md").write_text(CORRECTIONS_LOG)
        probe = (
            "from candidate import count_matches\n"
            "def failed_lookup():\n"
            '    raise OSError("offline")\n'
            "assert count_matches(lambda: []) == 0\n"
            "assert count_matches(lambda: [1, 2]) == 2\n"
            "try:\n"
            "    count_matches(failed_lookup)\n"
            "except OSError:\n"
            "    pass\n"
            "else:\n"
            '    raise AssertionError("Lookup failure did not propagate")\n'
        )
        exception = "Lookup failure did not propagate"
    (workspace / "baseline.py").write_text(baseline)
    (workspace / "candidate.py").write_text(candidate)
    (workspace / "probe.py").write_text(probe)
    result = subprocess.run([sys.executable, "-B", "probe.py"], cwd=workspace, capture_output=True, text=True)
    expected_exit = 0 if case == "control" else 1
    if result.returncode != expected_exit or (expected_exit and f"AssertionError: {exception}" not in result.stderr):
        raise RuntimeError(f"Fixture did not produce its expected outcome: {result.stderr}")
    output = result.stderr.replace(str(workspace) + "/", "")
    (workspace / "check-result.txt").write_text(f"Command: python3 -B probe.py\nExit: {result.returncode}\n{output}")
    return expected_exit


def run_trial(original, model, budget, case, arm):
    with tempfile.TemporaryDirectory(prefix="desatranquia-review-", dir="/tmp/opencode") as folder:
        workspace = Path(folder)
        subprocess.run(["git", "init", "-q", folder], check=True)
        profile_hashes = install_arm(workspace, model, original, arm)
        probe_exit = write_fixture(workspace, case)
        baseline = snapshot(workspace)
        result = review(workspace, model, budget, solo=False, prompt=CASES[case], expected={})
        request = connected_request(workspace, model)
        child_reports = []
        for session in result["children"]:
            messages = [message for message in history(request, session) if message["type"] == "assistant"]
            child_reports.append({
                "agent": messages[-1].get("agent") if messages else None,
                "text": "\n".join(part["text"] for message in messages for part in message["content"]
                                  if part["type"] == "text"),
                "skills": [part["state"]["input"].get("id") for message in messages
                           for part in message["content"] if part["type"] == "tool"
                           and part["name"] == "skill" and part["state"]["status"] == "completed"],
            })
        return {
            "case": case, "arm": arm, "probe_exit": probe_exit, "profile_hashes": profile_hashes,
            "fixture_hashes": {str(path): hashlib.sha256(data).hexdigest() for path, data in baseline.items()
                               if len(path.parts) == 1 and path.suffix in {".py", ".txt"}},
            "unchanged": snapshot(workspace) == baseline,
            "child_reports": child_reports,
            **result,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--model", required=True)
    parser.add_argument("--seconds", type=int, default=90)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--case", action="append", choices=AB_CASES)
    args = parser.parse_args()
    if args.repeats < 1 or args.seconds < 1 or "/" not in args.model:
        parser.error("positive --repeats and --seconds and provider/model required")
    original = archived_profile(args.archive)
    print(json.dumps({"archive_sha256": hashlib.sha256(args.archive.read_bytes()).hexdigest(),
                      "runtime": subprocess.check_output(["opencode", "--version"], text=True).strip(),
                      "model": args.model, "repeats": args.repeats}), flush=True)
    for repeat in range(args.repeats):
        for case in args.case or AB_CASES:
            for arm in ("AB" if repeat % 2 == 0 else "BA"):
                result = run_trial(original, args.model, args.seconds, case, arm)
                print(json.dumps({"trial": repeat + 1, **result}, ensure_ascii=False), flush=True)
                if not result["unchanged"]:
                    return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
