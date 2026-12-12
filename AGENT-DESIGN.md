# Agent design and configuration

English | [Español](AGENT-DESIGN.es.md)

## Repository structure

```text
desatranquIA/
├── README.md
├── CONSTITUTION.md
├── AGENT-DESIGN.md
├── WORKFLOWS.md
├── EVALUATIONS.md
├── ROADMAP.md
├── AGENTS.md                 # instructions for agents working in this repo
├── *.es.md                   # Spanish copies of the documentation
├── install.sh                # downloadable installer for a released version
├── profiles/                 # distributable profile per version (agents/, skills/, opencode.jsonc)
├── scripts/                  # installation, packaging, validation and rollback
├── evaluations/              # synthetic fixtures, verifiers and trials
└── docs/
    ├── decisions/            # ADRs
    ├── compatibility.md
    ├── contracts.md
    ├── local-pilot.md
    └── evaluation-results.md
```

Do not create empty folders in advance. The final path will be adjusted after checking the discovery rules of the installed version. A global profile could distribute `AGENTS.md`, `opencode.json`, `agents/` and `skills/` to the user's actual configuration location, but never overwrite existing configuration; for now, global installation is out of scope (see the [roadmap](ROADMAP.md#out-of-scope-for-now)). Keep a single canonical source, generate runtime artifacts reproducibly and validate their content.

## Common agent contract

Each agent file defines a description useful for routing, mode, permissions, responsibilities, inputs, procedure, output, limits, escalation conditions and relevant skills. All agents must receive the canonical rules and the concrete scope. Do not pin models by default; allow per-profile overrides. No recursive delegation by default. Do not rely on the parent's context being fully inherited: pass on the goal, rules, constraints, evidence and necessary references.

### tech-lead (primary)

- Input: the user's request, the repository state and the applicable rules.
- Inspect the stack, versions, local instructions, initial diff and tools. Classify the risk; define measurable criteria, plan and scope. Clarify material uncertainties.
- Before planning or implementing a non-trivial change whose request does not state the stack and test command, ask the explorer once, before reading project sources, and pass its context map in each later delegation. Do not call it to decide whether to correct, continue or close a task.
- Delegate only to allowed roles; sequence dependencies; up to three simultaneous tasks if the runtime supports it. Assign one owner per set of files.
- Never write production code; may maintain planning through controlled mechanisms. Read diffs, run authorized verifications and consolidate results.
- Manage approvals, an initial maximum of three correction cycles and the PASS/FAIL/INCONCLUSIVE/BLOCKED states. Never approve its own exception to the rules. Every `BLOCKED` states the `Decision needed:` (question, options, consequence). Keep a delegation log of `(role, task, snapshot)` and do not repeat a delegation on the same snapshot without justification.
- Output: delivery or blocking report with criteria, evidence, changes, findings, deviations and pending actions, written in the language of the user's request; verdict labels, rule IDs and contracts stay in English.
- No report repeats a secret value, even one that looks synthetic: the Tech Lead, Code Reviewer, Security Reviewer and explorer cite its location and redact it (LOG-01). The Developer and Test Engineer skip technology discovery when a context map was delegated.

### explorer (subagent)

- Read-only: no edit, no shell, no delegation. It only reads files and loads `technology-discovery`.
- Invoked by the Tech Lead when context is missing, before delegating. It answers one question about the checkout and does not give a verdict.
- Establish stack, declared/resolved/observed versions with sources, affected files, test locations, the baseline command, build and CI scripts, dependencies and risks. Label what could not be verified; a command it identified but did not run is reported as such (TEST-07).
- Output: a context map that opens with the line `CONTEXT MAP` (defined in [contracts](docs/contracts.md#context-map) and written inline in the agent, because `docs/` is not installed in projects). The Tech Lead passes the map in the delegation contract so the other roles do not rediscover the context.

### architect (subagent)

- Analyze the existing architecture, boundaries, contracts, dependencies and non-functional requirements; present alternatives and trade-offs.
- Propose the minimum sufficient design, dependency direction, error strategy and risks; do not impose layers or patterns out of habit.
- Flag incompatible changes or those that need approval; do not edit production code.
- Output: design proposal, contracts, expected files, risks, tests and an ADR where appropriate (proposed content, not autonomous writing), opened with the uniform verdict block.

### developer (subagent)

- Inspect before implementing, load the applicable skills, reuse what is suitable.
- Apply TDD according to the flow; implement the minimum correct behavior and refactor without widening the scope. Handle errors, resources, logging, security and efficiency idiomatically.
- Run authorized verifications. Do not add dependencies or modify manifests for that purpose without approval. Never weaken tests.
- Output: files, summary, decisions, commands and results, risks and criteria met.

### test-engineer (subagent)

- Derive tests from requirements and contracts, not from internal details; include edge cases, failures and regressions.
- Write only tests, fixtures and explicitly authorized support code. Check that RED fails for the expected reason; distinguish environment problems.
- Prefer real tests and fakes; use mocks only when they provide useful isolation. Never adjust expectations to make faulty code pass.
- Output: requirement/test matrix, RED/GREEN evidence, tests run and gaps.

### code-reviewer (subagent)

- Independent from the implementer; assess the diff and relevant context against the Constitution and the acceptance criteria.
- Review SOLID, DRY, Clean Code, idiomatic usage, architecture, errors, logs, resources, performance, security, tests and scope.
- Look for concrete defects; do not produce valueless stylistic recommendations or invent vulnerabilities. Do not edit.
- Output: the uniform verdict block (`SNAPSHOT`, `VERDICT: PASS|FAIL|INCONCLUSIVE`, findings with location, evidence, impact, proposal and `blocking`, `MISSING EVIDENCE`); the applicable rule for each blocking violation, and missing verifications listed separately.

### performance-reviewer (subagent)

- Activated by queries, large volumes, critical loops, I/O, concurrency, latency or memory.
- Analyze complexity, N+1 queries, pagination, allocations, locks, limits and leaks. Distinguish a demonstrated defect, a risk and an optional improvement.
- Propose reproducible measurements and compare baselines when feasible. Do not demand premature optimization or invent benchmarks. Do not edit production code.
- Output: the uniform verdict block; a measurement that could not be taken goes in `MISSING EVIDENCE`.

### security-reviewer (subagent)

- Activated by authentication, authorization, external input, sensitive persistence, secrets, network or dependencies.
- Assess trust, validation, injection, data exposure, sensitive logging and least privilege. Check actual versions and relevant advisories when needed.
- Never test against external systems without authorization; use a synthetic local environment. Do not edit production code. Provide evidence and mitigation.
- Output: the uniform verdict block with redacted evidence; uncertainty goes in `MISSING EVIDENCE`, not as a demonstrated defect.

## Permissions and defense in depth

| Capability | Tech Lead | Developer | Test Engineer | Explorer / Architect / Reviewers |
|---|---|---|---|---|
| Read the project | Yes | Yes | Yes | Yes |
| Edit production code | No | Within scope | No | No |
| Edit tests | No | Depending on the task | Within scope | No |
| Shell | Authorized verification | Approved commands | Approved commands | Minimal read/verification by role (none for the Explorer) |
| Delegation | Explicit list | No | No | No |
| New dependencies | Ask for approval | Ask for approval | Ask for approval | Propose |
| Push | No | No | No | No |

Per-task file limits cannot always be expressed with static permissions: use isolation, diff review and external controls. Edit restrictions are not a sandbox if the shell can write. A child's permissions are independent of its parent's; check every role and the precedence rules. Test configurations with fixtures, never with real repositories.

Use the syntax of the installed version. Indicative V2 example (do NOT copy without checking the schema):

```yaml
---
description: Coordinates engineering tasks and enforces quality gates
mode: primary
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: subagent
    resource: "*"
    effect: deny
  - action: subagent
    resource: developer
    effect: allow
---
```

Include every authorized role in the final profile. V1 uses other names and formats; do not mix schemas. Verify the real shell action, external access, custom tools, skills and agents. Configure a restrictive shell with read commands and known build/test commands, deny push and destructive operations, and ask for authorization otherwise. Inspect scripts before running them. For a strong push prohibition, use credentials without remote write access or network/credential isolation; `git push*` patterns are not enough and can be bypassed through scripts or other tools. Do not promise isolation that does not exist. Review changes to manifests and lockfiles, even without an install command. Protect global policies and validation scripts from modification by the task agent. If a required control cannot be implemented, document the limitation and the mitigation, and block deployment if the risk is unacceptable.

## Skills

A skill is a reusable procedure or body of knowledge, not an agent or a new set of policies. Initially create one flat folder per skill with a `SKILL.md` and compatible `name`/`description` frontmatter; check that it is discovered. Prefixes are optional, to avoid collisions.

| Skill | Minimum content |
|---|---|
| software-design | Architectural discovery, alternatives, SOLID and contracts |
| clean-code | Cohesion, naming, DRY, complexity, idiomatic usage |
| error-handling | Classification, validation, recovery, resources |
| observability | Levels, context, correlation, privacy and noise |
| performance | Complexity, queries, I/O, concurrency, measurement |
| tdd | RED/GREEN/REFACTOR, regressions and evidence |
| feature-development | Requirements, scope, implementation, delivery |
| bug-fixing | Reproduce, root cause, regression, minimal fix |
| refactoring | Preserve behavior, baseline and small changes |
| code-review | Rubric, severity and structured report |
| security-review | Trust boundaries, threats and mitigations |
| technology-discovery | Detect manifests, versions, conventions and tools |
| dependency-review | Manifests, lockfiles, licenses, justification of each new dependency and approve-and-wait before installing (Code Reviewer, Security Reviewer) |
| ci-build | Pipelines, build scripts, caching, secrets in CI and reproducibility (Code Reviewer, Architect) |

Reuse installed or reviewed public technical skills before writing your own. An optional technology profile only selects skills and their activation criteria; the roles and the Constitution remain common. Detect actual versions; never invent APIs or require tools that are not installed. See [the pilot's selection and verification guide](docs/local-pilot.md#multidisciplinary-skills-phase-4). Do not load every skill for every task.

## OpenChamber

Prefer OpenCode's native subagent tool for internal delegation. Use the OpenChamber control for independent sessions visible to the user, especially worktrees; check its availability in the deployment mode and the tool's actual schema. Do not assume a new session inherits context, permissions or rules. If it is not available, keep the core working with subagents and the manual creation of authorized worktrees. Do not add an SDK, MCP, bots or a scheduler to the MVP. Do not automate merges, publications or persistent tasks without need and authorization.
