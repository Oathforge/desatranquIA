<div align="center">
  <img src="./assets/banner.webp" alt="desatranquIA" width="500" />

  <h1>DesatranquIA</h1>

  <p>
    <strong>Multi-Agent Software Engineering Ecosystem</strong>
  </p>

  <p>
    Built for OpenCode &amp; OpenChamber by
    <a href="https://github.com/Oathforge">Oathforge</a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/OpenCode-Compatible-333333" alt="OpenCode" />
    <img src="https://img.shields.io/badge/OpenChamber-Compatible-16a34a" alt="OpenChamber" />
    <img src="https://img.shields.io/badge/Status-In%20Development-orange" alt="Status" />
  </p>

  <p>English | <a href="README.es.md">Español</a></p>
</div>

<hr />

> A multi-agent software engineering ecosystem for OpenCode and OpenChamber. Fewer jams, more technical rigor.

**Status:** local candidate `0.1.0-rc.4`, pending review, with the publication gate still open. The eight-role profile and its installer have been tested on disposable fixtures. See the [results and limits](docs/evaluation-results.md), the [roadmap](ROADMAP.md) and the [changelog](CHANGELOG.md).

## Goals

Deliver software that is correct, maintainable, efficient, secure, idiomatic and verifiable. Automate coordination without replacing human judgment on high-impact decisions. Stay independent of the language, the LLM provider and the framework. Java and Spring Boot will be optional profiles, not requirements of the core.

## Documentation

| File | Purpose |
|---|---|
| [CONSTITUTION.md](CONSTITUTION.md) | Engineering and autonomy rules with stable identifiers |
| [AGENT-DESIGN.md](AGENT-DESIGN.md) | Roles, skills, contracts, permissions and integration |
| [WORKFLOWS.md](WORKFLOWS.md) | Execution protocols and quality gates |
| [ROADMAP.md](ROADMAP.md) | Status and next steps |
| [EVALUATIONS.md](EVALUATIONS.md) | Agent evaluations and regressions |
| [docs/evaluation-results.md](docs/evaluation-results.md) | Evaluation results and limitations |
| [docs/local-pilot.md](docs/local-pilot.md) | Permissions, reproducible pilots and the OpenChamber fallback |

Every document has a Spanish copy next to it (`*.es.md`).

## Architecture

```mermaid
flowchart TD
    U[User] --> TL[Tech Lead]
    C[Engineering Constitution] -.-> TL
    C -.-> S[Shared standards]
    TL --> A[Architect]
    TL --> D[Developer]
    TL --> T[Test Engineer]
    TL --> R[Code Reviewer]
    TL --> P[Performance Reviewer]
    TL --> X[Security Reviewer]
    TL --> EX[Explorer]
    S -.-> A & D & T & R & P & X
    EX -.->|context map| TL
    A & D & T & R & P & X --> Q[Quality Gate coordinated by the Tech Lead]
    Q -->|Verified| E[Delivery]
    Q -->|Findings| TL
```

OpenCode provides the agents, permissions, instructions and skills. OpenChamber provides the supervision interface, sessions and worktrees. desatranquIA contributes the policies, protocols, profiles and evaluations. The first version needs no external orchestration framework.

| Agent | Responsibility | Activation |
|---|---|---|
| Tech Lead | Classify, plan, delegate, verify and escalate | Always |
| Architect | Design, contracts, trade-offs and boundaries | Complex changes |
| Developer | Implementation and refactoring | Code changes |
| Test Engineer | TDD, regressions and functional verification | Behavior changes |
| Code Reviewer | Independent review of design, code and tests | Relevant changes |
| Performance Reviewer | Complexity, I/O, resources and measurements | Performance risk |
| Security Reviewer | Security, privacy and permissions | Sensitive changes |
| Explorer | Read-only context map (stack, versions, tests, baseline, risks) before delegating | Missing context |

## Principles

- Pragmatic Clean Architecture: apply boundaries and dependencies suited to the problem, not layers by dogma.
- SOLID, DRY, Clean Code, Fail Fast, expressive naming and no magic business values.
- Idiomatic good practices for the language, explicit error handling, useful logging and efficiency proportionate to the expected volume.
- TDD when feasible, regression, unit and integration tests; avoid unnecessary mocks.
- No dependencies without approval, no changes outside the scope, no automatic push, and documented deviations.
- Verify with deterministic tools; an agent's claim is not proof.

## Adaptive flow

```mermaid
flowchart TD
    U[Request] --> C{Complexity and risk}
    C -->|Trivial| D[Developer]
    C -->|Moderate| P[Plan and acceptance criteria]
    C -->|Complex| A[Architect and plan]
    A --> H{High-impact decision?}
    H -->|Yes| O[Human approval]
    H -->|No| P
    O --> P
    P --> T[TDD and implementation]
    D --> Q[Proportionate verification]
    T --> R[Independent review and specialists by risk]
    R --> Q
    Q --> G{Quality Gate}
    G -->|PASS| F[Delivery with evidence]
    G -->|FAIL with attempts left| T
    G -->|Blocker or limit| E[Escalate to the user]
```

## Multi-agent TDD

```mermaid
sequenceDiagram
    participant L as Tech Lead
    participant T as Test Engineer
    participant D as Developer
    participant R as Code Reviewer
    L->>T: Contract and acceptance criteria
    T->>T: RED - check the expected failure
    T-->>L: RED evidence
    L->>D: Implement the behavior
    D->>D: GREEN and REFACTOR
    D-->>L: Diff and results
    L->>R: Review code and tests
    R-->>L: Findings and verdict
    alt Blocking findings
        L->>D: Fix and verify again
    else No blockers
        L->>L: Quality Gate and delivery
    end
```

## Workspace strategy

```mermaid
flowchart LR
    subgraph Shared[Shared workspace]
        L1[Tech Lead] --> T1[Test Engineer]
        T1 --> D1[Developer]
        D1 --> R1[Reviewer]
        T1 & D1 & R1 -.-> W[Single checkout]
    end
    subgraph Isolated[Isolated worktrees]
        L2[Tech Lead] --> A2[Task A]
        L2 --> B2[Task B]
        A2 --> W1[Worktree A]
        B2 --> W2[Worktree B]
        W1 & W2 --> I[Controlled integration]
    end
```

By default, use subagents and a shared checkout, with sequential or disjoint writes. Isolate truly independent tasks or alternative implementations; never merge automatically without an integration policy and tests. Use independent OpenChamber sessions when they should be visible to and managed by the user; do not confuse them with OpenCode's internal delegation.

## Quality Gate

```mermaid
flowchart TD
    D[Candidate diff] --> V[Deterministic verification]
    D --> R[Semantic review]
    V --> B[Build, lint, types, tests, analysis]
    R --> S[Design, requirements, errors, logs, efficiency]
    B & S --> G{Meets the Constitution and DoD?}
    G -->|Yes| P[PASS]
    G -->|No| F[FAIL and fix]
    G -->|Insufficient evidence| I[INCONCLUSIVE]
```

No score compensates for a blocking defect. Findings must include evidence, impact, the rule and a proposed fix.

## Roadmap

```mermaid
flowchart LR
    P0[0. Discovery] --> P1[1. Foundations]
    P1 --> P2[2. Multi-agent core]
    P2 --> P3[3. Specialists]
    P3 --> P4[4. Skills and languages]
    P4 --> P5[5. OpenChamber and worktrees]
    P5 --> P6[6. Evaluation and distribution]
```

## Install in a project

`install.sh` downloads the package of a tagged version and checks its SHA-256 checksum and its integrity manifest before running anything. It then delegates to `scripts/install-local.py`. It installs into the project you point it to (local scope), never uses `sudo` and does not touch global configuration. Download it, review it and run it as separate steps:

```bash
curl -fsSLO https://github.com/Oathforge/desatranquIA/releases/download/v0.1.0-rc.4/install.sh
less install.sh
sh install.sh                     # wizard: project, agents, preview and confirmation
```

Without a terminal, state the scope explicitly:

```bash
sh install.sh --target ~/src/my-project --agents opencode --dry-run
sh install.sh --target ~/src/my-project --agents opencode --yes
sh install.sh uninstall --target ~/src/my-project --yes
```

- **Origin:** by default, the version pinned in the script. You can ask for another one with `--version vX.Y.Z`. `--channel main` is the development channel: it resolves a single commit of `main` and downloads it with Git. `--commit SHA` pins a specific commit, and `--package FILE` uses a local package, which must have `FILE.sha256` next to it. The inventory (`.desatranquia-local/manifest.json`) records the installed version or commit.
- **Integrity:** the script rejects the package if the checksum does not match, if a file disagrees with the manifest, if there are extra files or if the version is not the one requested. In that case it writes nothing to the project. The `main` channel has no published checksum: the manifest only detects corruption, not tampering at the source.
- **Removal:** `uninstall` uses the same rollback as the local installer and preserves edited and unrelated files.
- **Recommendations:** at the end, the script suggests [RTK](https://github.com/rtk-ai/rtk), [CodeGraph](https://github.com/colbymchenry/codegraph), [Context7](https://github.com/upstash/context7) and [Playwright MCP](https://github.com/microsoft/playwright-mcp). It neither installs nor enables any of them.

Global user installation is not part of this version: the profile depends on the project configuration (`default_agent`, policies and `instructions`).

### Publishing a version

Publication is automatic. When a commit reaches `main`, the [`release.yml`](.github/workflows/release.yml) workflow reads `DESATRANQUIA_VERSION` from `install.sh`. If that version already has a release, it does nothing: it never overwrites a publication. Otherwise it runs the installer tests, builds the package from the exact commit and creates the release and its tag. The notes come from the matching section of the CHANGELOG, and versions with a suffix (`-rc.N`) are marked as prereleases.

To publish a new version, in the same PR:

1. Bump `DESATRANQUIA_VERSION` in `install.sh`.
2. Update the version in the download URL of this README (and its Spanish copy) and in the header of `install.sh`.
3. Add its `## X.Y.Z…` section to the CHANGELOG (and its Spanish copy).

To build the package locally, from a clean tree:

```bash
python3 -B scripts/build-package.py --version v0.1.0-rc.4 --output dist/
```

This produces `desatranquia-<version>.tar.gz` (reproducible, with only the installation files, `VERSION` and `MANIFEST.sha256`), its `.sha256` and `install.sh`.

## Install and remove in a local fixture

From the candidate's root, on Linux with Git, Python and OpenCode available:

```bash
fixture=$(mktemp -d /tmp/opencode/desatranquia-demo-XXXXXX)
git init -q "$fixture"
python3 -B scripts/install-local.py install --target "$fixture" --dry-run
python3 -B scripts/install-local.py install --target "$fixture" --yes
python3 -B scripts/install-local.py install --target "$fixture" --yes
(cd "$fixture" && opencode debug agents --standalone)
python3 -B scripts/install-local.py rollback --target "$fixture" --dry-run
python3 -B scripts/install-local.py rollback --target "$fixture" --yes
```

Choose the coding agent with `--agents opencode`, `--agents claude-code` or `--agents all` (also `opencode,claude-code`). In a terminal, if you omit `--agents`, the installer shows a multiple-choice menu; without a terminal it uses `opencode`. For Claude Code it generates `.claude/agents/` (subagents with `tools` and `skills` derived from the profile), `.claude/skills/`, `.claude/rules/desatranquia-constitution.md` (the Constitution, loaded automatically) and `.claude/settings.json` (default agent `desatranquia-tech-lead` and `deny` rules equivalent to the profile's). Run it with `claude` in the project. Known limitations: Claude Code cannot restrict a subagent's edit tool by path (the `tests/` limit of `desatranquia-test-engineer` remains an instruction, not a control), and each role's skills are preloaded in full. The agent selection is fixed at installation time: to change it, run `rollback` first. This support has only been tested with the installation tests; it still has to be validated with a real Claude Code session.

Repeating `install` verifies the intact installation and exits without writing. The installer preserves `AGENTS.md` and unrelated agents/skills; it copies `CONSTITUTION.md` from the canonical original and loads it through `instructions`. It keeps a backup of the profile files and the ownership inventory in `.desatranquia-local/`; it does not store credentials or copy existing configuration. `--yes` confirms the operation on that target. An installation in a real project must be approved and reviewed separately.

During an authorized pilot, open OpenCode in the fixture's directory and select `desatranquia-tech-lead`. Select the model in the session. In OpenChamber Web you can also open the project and watch the Tech Lead's subtasks. Review the contract, paths and commands before granting one-off permissions.

Example: "Implement customer pagination without modifying the existing public contract. Apply TDD and check that no N+1 queries are introduced." The user should not have to repeat the global rules.

### Troubleshooting

- **Collisions:** the installer aborts if local OpenCode configuration, `CONSTITUTION.md` or a conflicting profile path already exists. It does not merge JSON/JSONC or replace identical files of unknown origin. Use a clean fixture or review the integration manually. Before a real pilot, also inspect global sources and parent directories: the installer's detection is local and based on known paths.
- **Incomplete rollback:** if there are replaced or edited files, or unrelated entries in the inventory, the rollback removes its own intact copies and returns code `1`. It preserves unrelated files and the backup. Preview, review the conflicts and, where appropriate, move those files to paths you want to keep before repeating. `--dry-run` does not write; omitting `--yes` in an operation that would change files returns code `2`.
- **Interrupted installation:** once the inventory has been published, first run `rollback --dry-run` and, after reviewing it, `rollback --yes`; run `install` again only when the target is clean. Operate with the fixture closed to concurrent edits. The installer uses hard links and a directory lock between its own runs; the target and the inventory must be on the same compatible file system.
- **Profile not visible:** check the exact directory with `opencode debug config --standalone` and `opencode debug agents --standalone`. If OpenChamber is missing, use [native delegation in OpenCode](docs/local-pilot.md#manual-fallback).

```bash
python3 -B evaluations/phase6/test_install.py -v
python3 -B evaluations/phase6/test_install_agents.py -v
python3 -Bu evaluations/phase6/no_push.py
```

## Proposed initial decisions

One orchestrator, eight final roles, up to three concurrent tasks and up to three correction cycles per task; these limits are adjustable initial policies, not guaranteed runtime capabilities. Prompts in English; the Tech Lead answers in the language of the user's request. Commits only after approval (conservative proposal); automatic push forbidden. Independent reviews for relevant changes. Do not pin models until availability and costs are known. Do not introduce infrastructure dependencies without approval.

## Compatibility and sources

Check the installed version before generating configuration: the permission and agent syntax has changed between versions. Validate actual loading and behavior, not just valid JSON. Documentation consulted on 2026-11-28:

| Component | Verified scope |
|---|---|
| OpenCode | CLI and server **2.4.2**; V2 profile and eight roles on Linux. Other versions and platforms pending. |
| Installer | **Python 3.14.10** on Linux; standard library, hard links and `flock` locking. Git **2.56.1** was used in the fixtures. |
| OpenChamber | Web and CLI **2.8.1** in Phase 5 (exact daemon version not certified). Optional for the core. |
| Java and Playwright | Optional, used in specific verifications of earlier phases; not required to install, remove or use the core. |

- [OpenCode: agents](https://opencode.ai/docs/agents/)
- [OpenCode: configuration](https://opencode.ai/docs/config/)
- [OpenCode: rules](https://opencode.ai/docs/rules/)
- [OpenCode: skills](https://opencode.ai/docs/skills/)
- [OpenChamber: Agent Control Tool](https://docs.openchamber.dev/agent-control-tool/)
- [OpenChamber: Worktree Sessions](https://docs.openchamber.dev/worktrees/)
- [Agent control implementation](https://github.com/openchamber/openchamber/blob/main/packages/web/server/lib/agent-tool/DOCUMENTATION.md)

The six Mermaid diagrams in this README and the one in `WORKFLOWS.md` were rendered to SVG with a local Mermaid bundle and Chromium; the [Phase 6 evaluation](evaluations/phase6/README.md) contains the command. How the future hosting renders them is still to be checked.
