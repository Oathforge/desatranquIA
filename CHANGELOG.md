# Changelog

English | [Español](CHANGELOG.es.md)

## Unreleased (0.1.0-rc.3)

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
