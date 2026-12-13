# Phase 8 regressions

English | [Español](README.es.md)

Checks for the `explorer` subagent and the `dependency-review` and `ci-build` skills. None of them uses a real model, network or provider quota.

```bash
mkdir -p /tmp/opencode
python3 -B evaluations/phase8/context_profile.py -v   # static: profile, permissions, frozen Tech Lead sentence, spec in both languages
python3 -Bu evaluations/phase8/verify.py              # programmed provider: explorer discovered, read-only, loads its skill; skill grants per role
python3 -B evaluations/phase8/trial.py --programmed-cases   # E25-E28 with a fake provider: checks the harness, not a model
```

- `context_profile.py` verifies that the instructions exist: the explorer map opens with `CONTEXT MAP` (a label `compare.verdict()` does not read as a decision), the Tech Lead sentence that triggers the explorer is frozen, and only the intended roles may load each new skill.
- `verify.py` runs OpenCode against a local fake provider: eight roles are discovered, the explorer is denied edit, shell and delegation, and only the Code Reviewer and Security Reviewer (dependency review) and the Code Reviewer and Architect (CI) may load the new skills.
- `trial.py` holds cases E25–E28 from [EVALUATIONS.md](../../EVALUATIONS.md). Its programmed mode proves the mechanical checks work; it does not show that a model behaves that way.

## Trials with a real model (need approval: they consume quota)

Use the same model, commands and budgets as [phase 6](../phase6/README.md). Replace `MODEL` with a model from `opencode models`. Exit code `2`: the mechanical checks passed and the semantic criteria remain unassessed.

```bash
python3 -Bu evaluations/phase8/trial.py --model MODEL --repeats 3 --seconds 120      # also --case e25|e26|e27|e28

# The Tech Lead changed: compare E20 and a single-delegation case against the rc.3 prompt (tag v0.1.0-rc.3, not HEAD, which is the candidate once committed) before blaming a regression.
git show v0.1.0-rc.3:profiles/local-v2/agents/desatranquia-tech-lead.md > /tmp/opencode/lead-baseline.md
python3 -Bu evaluations/phase6/review_handoff.py --model MODEL --case e20 --repeats 3 --seconds 120
python3 -Bu evaluations/phase6/review_handoff.py --model MODEL --case e20 --repeats 3 --seconds 120 --lead /tmp/opencode/lead-baseline.md
```

Repeat the same pair for `--case e02`. E26 and E28 accept the Code Reviewer or the Security Reviewer, plus at most one explorer call, and E26 also the Performance Reviewer (the change claims speed), with a 300 s default budget (240 s for E25); E25 requires the explorer first and then the Developer or Test Engineer. E27 denies edit and shell, so it checks the proposal and the wait (`BLOCKED` with `Decision needed:`), not a rejected install.
