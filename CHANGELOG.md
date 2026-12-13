# Changelog

English | [Español](CHANGELOG.es.md)

## 0.1.0-rc.5 — 2026-12-12

- Fix: the Tech Lead could skip the explorer after reading an unfamiliar project itself. It now delegates to the explorer before reading project sources, when a non-trivial change is requested without stating the stack and test command. It does not call the explorer to decide whether to correct, continue or close a task.
- E26 accepts the Performance Reviewer for a change justified by speed, with a 300 s default budget.
- Real-model trials follow a [protocol](EVALUATIONS.md#real-model-trial-protocol): cases selected by the changed files, a sequential repetition rule and a versioned ledger (`evaluations/run_trials.py`). The phase 8 cases now reject a role called twice.

## 0.1.0-rc.4 — 2026-12-09

- New read-only `desatranquia-explorer` subagent: it returns a context map (`CONTEXT MAP`: stack, versions, affected files, tests, baseline command, risks) before work is delegated. The Tech Lead calls it once when the stack, affected files or test command are unknown and passes the map in the delegation contract (`context_map`). It has no shell, edit or delegation. The profile now has eight roles.
- New skill `desatranquia-dependency-review` (Code Reviewer, Security Reviewer): manifests, lockfiles, licenses, justification of each new dependency and the approve-and-wait flow before installing (`CTRL-01`).
- New skill `desatranquia-ci-build` (Code Reviewer, Architect): pipelines, build scripts, caching, secrets in CI and reproducibility. The profile now has fourteen skills.
- New cases E25–E28 in [EVALUATIONS.md](EVALUATIONS.md) and regressions in `evaluations/phase8/`; tests that counted seven roles now count eight. The installer and the package needed no code change.
- Real-model trials ran ([results](docs/evaluation-results.md#phase-8-series-explorer-dependency-and-ci-skills)): no regression in E20/E02; E25 and E26 have open items with `gpt-6.2-sol`.
- No report may repeat a secret value, and the Test Engineer no longer reloads technology discovery when a context map was delegated.
- Fixed evaluation harness bugs: the E26–E28 routing check rejected the allowed explorer call, budget exhaustion called a nonexistent abort endpoint, a later child verdict was not detected, and the phase 5 worktree check raced on the first database migration.

## 0.1.0-rc.3 — 2026-12-09

- Uniform verdict: the Code Reviewer, Performance Reviewer, Security Reviewer and Architect open their report with the same block (`VERDICT: PASS|FAIL|INCONCLUSIVE` as the first line, `SNAPSHOT`, `FINDINGS` with `blocking`, `MISSING EVIDENCE`). It is defined in the [contracts](docs/contracts.md#verdict-block) and written inline in each agent, because `docs/` is not installed in projects.
- Actionable `BLOCKED`: the Tech Lead states `Decision needed:` with the question, the options and the consequence of each.
- Delegation log: the Tech Lead records `(role, task, snapshot)` and does not repeat a delegation on the same snapshot without a reason.
- New static regression `evaluations/phase7/protocol_profile.py`. Not yet evaluated with a real model.

## 0.1.0-rc.2 — 2026-12-08

- Downloadable `install.sh`: interactive wizard and a non-interactive mode with an explicit `--target`. It downloads the pinned version, a `--version`, the `--channel main` channel (a single commit), a `--commit` or a local `--package`. It verifies the SHA-256 checksum and the manifest before running the package, delegates to `scripts/install-local.py`, never uses `sudo` and ends with optional recommendations that it does not install.
- `scripts/build-package.py` builds the reproducible release package (installation files only, plus `VERSION` and `MANIFEST.sha256`), its checksum and `install.sh`.
- `install-local.py --source` records the installed version or commit in the inventory.
- Automatic publication: when a commit reaches `main`, the `release.yml` workflow creates the release for the pinned version if it does not exist yet, with the package, its checksum and `install.sh`.
- Global user installation is out of scope.
- Documentation in English, with Spanish copies (`*.es.md`). The Constitution installed in projects is now in English.
- Installer, package builder and release workflow messages in English.
- The Tech Lead answers in the language of the user's request (previously the documented policy was Spanish); verdict labels, rule IDs and contracts stay in English.

## 0.1.0-rc.1 — 2026-11-29 (local candidate)

- Local OpenCode V2 profile with seven roles, twelve shared skills and a canonical Constitution. Java, OpenChamber and Playwright are optional.
- Installation and removal with preview, confirmation, collision detection, backup and inventory. Rollback preserves edited, replaced and unrelated files.
- Reproducible deterministic regressions, trials with a connected model, single-agent versus team comparison and Mermaid verification. See the [evaluation results](docs/evaluation-results.md) and their limitations.
- Candidate for local review; not published and not certified as a stable release.
