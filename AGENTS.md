# Instructions for agents working in this repository

This repository contains the desatranquIA profile, not a project that uses it. Apply [CONSTITUTION.md](CONSTITUTION.md) to your own work as well, and keep its IDs when reasoning, reviewing or recording a deviation.

- **Canonical source:** the profile lives in `profiles/local-v2/` (agents, skills, `opencode.jsonc`). Do not create an `.opencode/` directory at the root: it would activate in this checkout. The specifications are in [AGENT-DESIGN.md](AGENT-DESIGN.md) and [WORKFLOWS.md](WORKFLOWS.md).
- **Changes to roles or skills:** update the specification and the profile together, and run the deterministic regressions in [evaluations/phase6/README.md](evaluations/phase6/README.md). Trials with a real model run only with approval, because they consume provider quota.
- **Real-model trials:** run `evaluations/run_trials.py` as described in [EVALUATIONS.md](EVALUATIONS.md#real-model-trial-protocol); do not choose cases or repetitions by hand.
- **Tests:** use only synthetic fixtures and temporary directories; never real repositories, credentials or data (`CTRL-08`).
- **Limits:** do not add dependencies, do not modify global configuration and do not commit without approval. Never push (`CTRL-01`, `CTRL-02`).
- **Documentation:** English is the primary language. Each public document has a Spanish copy (`*.es.md`); update both together.
- **Roadmap:** pending work is in [ROADMAP.md](ROADMAP.md).
