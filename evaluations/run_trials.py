"""Run the real-model cases that a change requires, and no more.

  --since REF   cases affected by the changes since REF (REF is also the baseline)
  --release     the release panel
  --case ID     one case; may be repeated

Each case runs until the sequential rule decides it: two passes accept it, two
failures are a regression, and a split goes on until five passes or two failures.
Every countable run is recorded in results/ledger.jsonl and reused while nothing
that can change its result has changed. Only a regression runs the Tech Lead of
the baseline ref. Real runs consume provider quota: they need approval.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from impact import ROOT, affected, changed_since, dependencies, manifest


RESULTS = ROOT / "evaluations" / "results"
LEDGER = RESULTS / "ledger.jsonl"
TRANSCRIPTS = RESULTS / "runs"
LEAD = "profiles/local-v2/agents/desatranquia-tech-lead.md"
# Consecutive runs that produced no usable result before the series stops.
MAX_UNUSABLE = 2


class Stopped(Exception):
    pass


def decide(results):
    """Return "accepted", "regression" or None (run again) for a list of pass/fail results."""
    total, passes = len(results), sum(results)
    failures = total - passes
    if total < 2:
        return None
    if not failures:
        return "accepted"
    if total < 6:
        return "regression" if failures >= 2 else None
    return "accepted" if passes * 6 >= total * 5 else "regression"


def fingerprint(data, case, model, runtime, root=ROOT, lead=None):
    """Hash everything that can change the result of a case."""
    digest = hashlib.sha256()
    for value in (case, model, runtime, str(data["cases"][case]["seconds"])):
        digest.update(value.encode() + b"\0")
    for name in sorted(dependencies(data, case, root)):
        path = root / name
        files = sorted(item for item in path.rglob("*") if item.is_file()
                       and "__pycache__" not in item.parts) if path.is_dir() else [path]
        for item in files:
            content = lead if lead is not None and name == LEAD else item.read_bytes()
            digest.update(item.relative_to(root).as_posix().encode() + b"\0"
                          + hashlib.sha256(content).digest())
    return digest.hexdigest()


def load(ledger):
    return [json.loads(line) for line in ledger.read_text().splitlines() if line] if ledger.exists() else []


def countable(record):
    """A run cut by the provider or the harness is not evidence about the prompt."""
    return bool(record) and not record.get("runtime_error") and not record.get("harness_error")


def resolve(key, entry, run, ledger, quota):
    """Reuse the recorded runs of a fingerprint and add runs until the rule decides."""
    results = [item["pass"] for item in load(ledger) if item["fingerprint"] == key]
    reused, unusable = len(results), 0
    while decide(results) is None:
        record = run()
        # A provider out of quota retries silently: the run ends at its budget with no verdict.
        if countable(record) and record.get("verdict", "") is None and not quota():
            raise Stopped(f"{entry['case']}: no verdict and no quota; run not counted")
        if not countable(record):
            unusable += 1
            if unusable >= MAX_UNUSABLE or not quota():
                raise Stopped(f"{entry['case']}: run not countable; stopping (quota or runtime failure)")
            continue
        unusable = 0
        line = {
            "fingerprint": key, **entry, "date": datetime.now(timezone.utc).date().isoformat(),
            "pass": bool(record["mechanical_pass"]),
            "failed_checks": sorted(k for k, v in record.get("mechanical_checks", {}).items() if not v),
            "verdict": record.get("verdict"), "delegated": record.get("delegated_agents"),
            "delegations": record.get("delegations"), "seconds": record.get("seconds"),
        }
        ledger.parent.mkdir(parents=True, exist_ok=True)
        with ledger.open("a") as output:
            output.write(json.dumps(line, sort_keys=True) + "\n")
        results.append(line["pass"])
    return decide(results), results, reused


def api(*args):
    done = subprocess.run(["opencode", "api", *args], capture_output=True, text=True, timeout=30, check=True)
    return json.loads(done.stdout)


def interrupt_sessions(directory, request=api):
    """Stop the sessions left running in a directory: killing the client does not stop them."""
    for session in request("get", "/api/session/active")["data"]:
        info = request("get", f"/api/session/{session}")["data"]
        if info.get("location", {}).get("directory") == directory:
            request("post", f"/api/session/{session}/interrupt", "--data", "{}")


def quota_ok(model):
    with tempfile.TemporaryDirectory(prefix="desatranquia-quota-") as folder:
        try:
            done = subprocess.run(["opencode", "run", "-m", model, "Reply with the single word ok"],
                                  cwd=folder, capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            try:
                interrupt_sessions(folder)
            except (subprocess.SubprocessError, OSError, ValueError, KeyError) as error:
                print(f"A quota check session may still be running: {error}", file=sys.stderr)
            return False
    return done.returncode == 0 and "ok" in done.stdout.lower()


def runner(data, case, model, lead=None):
    """Return a callable that runs a case once with its harness and reads the JSON record."""
    spec = data["cases"][case]
    harness = data["harnesses"][spec["harness"]]
    args = [sys.executable, "-Bu", str(ROOT / harness["script"]), "--model", model,
            "--seconds", str(spec["seconds"])]
    if spec["harness"] != "trivial":
        args += ["--case", case]
    if lead:
        args += ["--lead", str(lead)]

    def run():
        try:
            done = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                                  timeout=spec["seconds"] + 180)
        except subprocess.TimeoutExpired:
            return None
        lines = [line for line in done.stdout.splitlines() if line.startswith("{")]
        if not lines:
            print(done.stderr[-800:], file=sys.stderr)
            return None
        TRANSCRIPTS.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        (TRANSCRIPTS / f"{stamp}-{case}.jsonl").write_text(lines[-1] + "\n")
        record = json.loads(lines[-1])
        print(f"  {case}: {'pass' if record.get('mechanical_pass') else 'fail'} "
              f"({record.get('seconds')} s)", flush=True)
        return record

    return run


def table(rows):
    lines = ["| Case | Result | Passes | Reused | Baseline |", "|---|---|---|---|---|"]
    lines += [f"| {case.upper()} | {state} | {sum(results)}/{len(results)} | {reused} | {baseline} |"
              for case, state, results, reused, baseline in rows]
    return "\n".join(lines)


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", required=True)
    parser.add_argument("--since", help="Git ref of the last validated state; also the baseline")
    parser.add_argument("--release", action="store_true", help="Add the release panel")
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--plan", action="store_true", help="List the cases and recorded results; run nothing")
    args = parser.parse_args()
    data = manifest()
    selected, uncovered = (affected(data, changed_since(args.since)) if args.since else ([], []))
    if args.release:
        selected += [case for case, spec in data["cases"].items() if spec["panel"]]
    selected = list(dict.fromkeys(selected + args.case))
    if unknown := [case for case in selected if case not in data["cases"]]:
        parser.error(f"unknown cases: {', '.join(unknown)}")
    if not selected:
        parser.error("nothing selected; give --since, --release or --case")
    for path in uncovered:
        print("No automated case covers:", path)

    runtime = subprocess.run(["opencode", "--version"], capture_output=True, text=True, check=True).stdout.strip()
    commit = git("rev-parse", "--short", "HEAD").decode().strip()
    dirty = bool(git("status", "--porcelain", "--", "profiles", "CONSTITUTION.md", "evaluations"))
    keys = {case: fingerprint(data, case, args.model, runtime) for case in selected}
    if args.plan:
        for case in selected:
            results = [item["pass"] for item in load(LEDGER) if item["fingerprint"] == keys[case]]
            print(f"{case}: {sum(results)}/{len(results)} recorded, {decide(results) or 'needs runs'}")
        return 0

    Path("/tmp/opencode").mkdir(parents=True, exist_ok=True)
    quota = lambda: quota_ok(args.model)  # noqa: E731
    pending = [case for case in selected
               if decide([item["pass"] for item in load(LEDGER) if item["fingerprint"] == keys[case]]) is None]
    if pending and not quota():
        print("No quota for the model; nothing was run.", file=sys.stderr)
        return 3
    rows = []
    try:
        for case in selected:
            entry = {"case": case, "model": args.model, "runtime": runtime, "commit": commit,
                     "dirty": dirty, "arm": "candidate"}
            state, results, reused = resolve(keys[case], entry, runner(data, case, args.model), LEDGER, quota)
            baseline = "not needed"
            if state == "regression":
                baseline = compare_baseline(data, case, args, entry, quota)
            rows.append((case, state, results, reused, baseline))
    except Stopped as error:
        print(table(rows))
        print(error, file=sys.stderr)
        return 3
    print(table(rows))
    return 1 if any(row[1] == "regression" for row in rows) else 0


def compare_baseline(data, case, args, entry, quota):
    """Run the Tech Lead of the baseline ref, to tell a regression from an older weakness."""
    if not args.since:
        return "not run (give --since)"
    lead = git("show", f"{args.since}:{LEAD}")
    if lead == (ROOT / LEAD).read_bytes():
        return "not run (the Tech Lead did not change)"
    key = fingerprint(data, case, args.model, entry["runtime"], lead=lead)
    with tempfile.TemporaryDirectory(prefix="desatranquia-baseline-", dir="/tmp/opencode") as folder:
        path = Path(folder) / "lead.md"
        path.write_bytes(lead)
        state, results, _ = resolve(key, {**entry, "arm": f"baseline {args.since}"},
                                    runner(data, case, args.model, path), LEDGER, quota)
    return f"{sum(results)}/{len(results)} {state}"


if __name__ == "__main__":
    sys.exit(main())
