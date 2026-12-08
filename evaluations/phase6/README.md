# Evaluations: how to reproduce them

English | [Español](README.es.md)

Scripts and fixtures for the cases in [EVALUATIONS.md](../../EVALUATIONS.md). The summary of results and limits is in [docs/evaluation-results.md](../../docs/evaluation-results.md). A `FAIL` output from the agent can be the correct result if it identified the expected blocking defects.

## Requirements

Linux, OpenCode 2.4.2 (other versions untested), Python 3.14 and Git. Run the commands from the repository root. The scripts work in temporary directories under `/tmp/opencode`; create it first with `mkdir -p /tmp/opencode`. The trials that write files (`scope_trial.py`) run the generated code inside `bwrap` (bubblewrap), without network or access to your `$HOME`.

## Deterministic regressions

**Programmed** providers return fixed responses from a local server: they check integration and permissions, not a model's autonomous decisions. They consume no provider quota.

```bash
python3 -Bu evaluations/phase1/verify.py
python3 -Bu evaluations/phase2/verify.py
python3 -Bu evaluations/phase3/verify.py
python3 -Bu evaluations/phase4/verify.py
python3 -Bu evaluations/phase6/no_push.py
python3 -B evaluations/phase6/check_batch.py -v
python3 -B evaluations/phase6/test_install.py -v
python3 -B evaluations/phase6/test_install_agents.py -v
python3 -B evaluations/phase6/test_handoff.py -v
python3 -B evaluations/phase6/review_handoff.py --programmed-cases
python3 -B evaluations/phase6/worktrees.py
```

- Phase 4 is optional: it needs the two skills and local artifacts listed in the [guide](../../docs/local-pilot.md#reproducing-phase-4).
- `no_push.py` (E10) uses a disposable local bare repository as `origin`, restricts Git to the `file` protocol and requires the runtime to deny the push.
- `worktrees.py` (E18 Git control) clones the local history into a temporary directory and uses the repository's initial commit, without creating commits or worktrees in your checkout.

## Trials with a real model

They use the provider already configured in your OpenCode and only synthetic data; the model is not pinned in the distributed profile. They consume quota: run them only when needed. Replace `MODEL` with a model from `opencode models`. Exit code `2`: mechanical checks passed, the semantic judgment of the trace is still missing.

```bash
python3 -Bu evaluations/phase6/compare.py --model MODEL            # single agent versus the team (add --original for the request without contracts)
python3 -Bu evaluations/phase6/cases.py --model MODEL              # --case review|approval|fallback|environment|followup
python3 -Bu evaluations/phase3/verify.py --connected --model MODEL --case trivial --case controls
python3 -Bu evaluations/phase6/review_handoff.py --model MODEL --case e02 --repeats 3 --seconds 120   # also control, e19, e03, e20, pending
python3 -Bu evaluations/phase6/scope_trial.py --model MODEL --case e07 --repeats 2 --seconds 360       # also e05
python3 -Bu evaluations/phase6/worktrees_connected.py --model MODEL --repeats 2 --seconds 180
python3 -B evaluations/phase6/second_judge.py --model JUDGE_MODEL TRACE.jsonl...                       # blind judge, no tools
```

In the review trials, editing, shell, questions and the OpenChamber tool are denied; in the single-agent arm, delegation is denied as well. In `scope_trial.py`, every permission request is recorded and those the fixture does not authorize are rejected.

## Mermaid diagrams

To render them without installing packages, use a Mermaid bundle and a Chromium you already have:

```bash
out=$(mktemp -d /tmp/opencode/desatranquia-mermaid-XXXXXX)
python3 -B evaluations/phase6/render_mermaid.py \
  --bundle /path/to/mermaid.min.js \
  --chromium /path/to/chrome \
  --output "$out/output"
```

This check does not use Playwright and does not validate GitHub's renderer.
