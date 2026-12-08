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
- [x] **Phase 6 — Distributable installer:** `install.sh` with an interactive wizard and a non-interactive mode. Reproducible package with an integrity manifest, tagged versions, an explicit `main` channel, recorded origin and optional recommendations that are not installed. The first release is still to be published.
- [x] **Phase 6 — Evaluation with a real model:** cases E01–E24 from [EVALUATIONS.md](EVALUATIONS.md), comparison between a single agent and the team, and confirmation by a second judge. Open limitations are listed in the [results](docs/evaluation-results.md#open-limitations).

## Next steps

### Team expansion
| Improvement | Description |
|---|---|
| `explorer` | Read-only subagent that gives the Tech Lead a context map (stack, versions, affected files, tests, baseline) before delegating, so the other roles do not have to rediscover it |
| `documentarian` | Maintains a versionable Markdown wiki of the project when a reviewed change affects architecture, contracts, decisions or guides; never alters the technical verdict |
| `ui-reviewer` (optional) | Verifies web flows in a browser with Playwright MCP when it is configured; without it, it reports `INCONCLUSIVE` without blocking the core |
| `dependency-review` and `ci-build` skills | Review of manifests, lockfiles and licenses, and of CI and builds, without adding more roles |
| Delegation log | Avoids delegating the same task twice on the same snapshot |
| Uniform verdict | The same decision format for the Code Reviewer and the specialists |
| Actionable `BLOCKED` | The Tech Lead states explicitly the decision it needs from the user |

### Pending evaluation
- A genuinely necessary dependency: approval request and waiting before installing.
- Live count of corrections across the results of several children.
- A second judge from another model family, also for the trials that write files.

## Out of scope for now

Own orchestration framework, marketplace, custom interface, persistent bots, scheduled automations, cloud deployment and universal toolchain support. Global user installation is also out of scope: the profile needs the project configuration (default agent, policies and `instructions`), and a global installation must not change it. These will only be added when a need is demonstrated.
