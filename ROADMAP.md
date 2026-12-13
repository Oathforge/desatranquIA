# Roadmap

English | [Español](ROADMAP.es.md)

desatranquIA is built in small, verifiable phases; the documentation refers to them as "Phase N". A phase is closed only with reproducible evidence ([evaluation results](docs/evaluation-results.md)); "verified" refers to the tested scope and does not imply a stable release.

## Done

- [x] **Phase 0 — Discovery and design:** compatibility with OpenCode V2 confirmed, per-project local installation as the pilot ([ADR 0001](docs/decisions/0001-piloto-local-v2.md), [compatibility](docs/compatibility.md)).
- [x] **Phase 1 — Constitution and permissions:** rules with stable IDs loaded through `instructions`, read-only permissions by default, push and destructive commands denied, delegation contracts ([contracts](docs/contracts.md)).
- [x] **Phase 2 — Multi-agent core:** Tech Lead, Developer, Test Engineer and Code Reviewer, with a RED → GREEN → independent review → verification flow.
- [x] **Phase 3 — Risk-based specialists:** Architect, Performance Reviewer and Security Reviewer, activated only when the task carries that risk.
- [x] **Phase 4 — Multidisciplinary skills:** twelve shared skills selected on demand, validated on Python, Spring and a control case without technical skills.
- [x] **Phase 5 — OpenChamber and worktrees:** visible sessions and parallel tasks isolated in Git worktrees, with a manual fallback when there is no native control.
- [x] **Phase 6 — Local installer:** preview, confirmation, collision detection, backup, idempotency and removal without losing unrelated files.
- [x] **Phase 6 — Distributable installer:** `install.sh` with an interactive wizard and a non-interactive mode. Reproducible package with an integrity manifest, tagged versions, an explicit `main` channel, recorded origin and optional recommendations that are not installed. `0.1.0-rc.2` is published as a pre-release.
- [x] **Phase 6 — Evaluation with a real model:** cases E01–E24 from [EVALUATIONS.md](EVALUATIONS.md), comparison between a single agent and the team, and confirmation by a second judge. Open limitations are listed in the [results](docs/evaluation-results.md#open-limitations).

## Next steps

### Phase 7 — Harden the delegation protocol
Fixes the findings of the real-model evaluation. It is cheap, checked with deterministic regressions and gives the later roles a stable base.
- [x] **Uniform verdict:** one decision block (snapshot, `VERDICT: PASS|FAIL|INCONCLUSIVE`, findings with location, rule, evidence, impact, correction and `blocking`, missing evidence) defined once in `docs/contracts.md` and used by the Code Reviewer, Performance Reviewer, Security Reviewer and Architect.
- [x] **Actionable `BLOCKED`:** every `BLOCKED` from the Tech Lead carries `Decision needed:` with the concrete question, the options and the consequence of each.
- [x] **Delegation log:** the Tech Lead records `(role, task, snapshot)` and does not repeat a delegation on the same snapshot unless it justifies it.
- [x] Specification, profile and regressions (`evaluations/phase7/`) updated together; `0.1.0-rc.3` changelog entry.

### Phase 8 — Context, dependencies and CI
- [x] **`explorer`:** read-only subagent that gives the Tech Lead a context map (stack, versions, affected files, tests, baseline, risks) before delegating, so the other roles do not have to rediscover it.
- [x] **`dependency-review` skill:** manifests, lockfiles, licenses and justification of each new dependency, with the approval-and-wait flow (covers the pending E05).
- [x] **`ci-build` skill:** pipelines, build scripts, caching, secrets in CI and reproducibility, without adding more roles.
- [x] Installer, package and tests updated for the new files; new cases E25+ in [EVALUATIONS.md](EVALUATIONS.md).
- [x] Phase closed on 2026-12-13 with the [closing series](docs/evaluation-results.md#closing-series-with-the-trial-protocol): every case accepted by the mechanical checks except `control`, a known limitation.

### Phase 9 — Documentation and UI review
- [ ] **`documentarian`:** maintains a versionable Markdown wiki of the project when a reviewed change affects architecture, contracts, decisions or guides; it can only write inside the wiki and never alters the technical verdict.
- [ ] **`ui-reviewer` (optional):** verifies web flows in a browser with Playwright MCP when it is configured; without it, it reports `INCONCLUSIVE` without blocking the core.
- [ ] Installer treats the `ui-reviewer` as optional; deterministic regression that the `documentarian` cannot write outside the wiki.

### Pending evaluation (no phase)
- Live count of corrections across the results of several children (E20).
- A native write attempt by a reviewer with a real model (E17).
- A second judge from another model family, also for the trials that write files (E05, E07, E18).
- E27: the `BLOCKED` decision offers options without the consequence of each, which the Tech Lead prompt requires.
- `control`: the Code Reviewer answers `INCONCLUSIVE` because the recorded run does not identify its revision, also with the `rc.4` Tech Lead; decide whether the reviewer or the fixture changes.

## Out of scope for now

Own orchestration framework, marketplace, custom interface, persistent bots, scheduled automations, cloud deployment and universal toolchain support. Global user installation is also out of scope: the profile needs the project configuration (default agent, policies and `instructions`), and a global installation must not change it. These will only be added when a need is demonstrated.
