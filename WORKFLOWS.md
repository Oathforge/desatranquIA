# Operating protocols

English | [Español](WORKFLOWS.es.md)

## Start of every task

1. Read the Constitution and the local rules; identify the stack, versions, tools and architecture. If the stack, affected files or test command are still unknown for a non-trivial change, the Tech Lead asks the Explorer once for a context map (see [contracts](docs/contracts.md#context-map)) and reuses it; the other roles do not rediscover it.
2. Inspect `git status` and the initial diff when Git is present; identify other people's changes and the relevant test baseline. Do not clean up or overwrite anything.
3. Define the goal, verifiable acceptance criteria, allowed scope, exclusions, constraints, dependencies and risks.
4. Classify the task and choose agents and skills. Ask for clarification only when it materially affects the result; do not block on minor preferences.
5. Plan tasks with owners and dependencies. Ask for approval before high-impact changes or new dependencies: a role that needs one proposes it (need, alternatives, license, version) and does not install it or edit manifests; the Tech Lead reports `BLOCKED` with `Decision needed:` and waits. Only the approved version is installed afterwards.

| Type | Minimum flow |
|---|---|
| Trivial, no functional change | Developer, proportionate verification |
| Bug | Reproduction, regression TDD, Developer, review according to impact |
| Feature | Plan, TDD, Developer, Reviewer, quality gate |
| Refactor | Baseline, design if complex, small changes, tests and review |
| Architecture / incompatible API | Architect, approval, implementation, review |
| Critical security or performance | The matching flow + specialist |

## States and coordination

```mermaid
stateDiagram-v2
    [*] --> Planned
    Planned --> Running
    Planned --> AwaitingApproval
    AwaitingApproval --> Running: approved
    AwaitingApproval --> Blocked: denied or pending
    Running --> Verifying
    Verifying --> Passed: sufficient evidence
    Verifying --> Correction: findings
    Correction --> Running: attempts left
    Correction --> Blocked: limit reached
    Verifying --> Inconclusive: missing evidence
    Running --> Blocked: impediment
    Passed --> [*]
```

Track state per task and session, not only per message. Initially use Markdown/YAML records in the planning or session workspace; do not create files in user repositories outside the authorized scope. At most three corrections and three simultaneous independent tasks, as an initial policy rather than a technical guarantee. Do not repeat a failed strategy without a diagnosis; escalate earlier if a permission is missing, there is a risk or there is no progress. Never delegate the same write to two agents; reviewers may read the same stable snapshot in parallel.

## Delegation contract (example)

```yaml
task:
  id: TASK-001
  parent: FEATURE-001
  objective: Implement customer pagination
  scope:
    allowed_paths: [src/customers/, tests/customers/]
    excluded_paths: [deployment/]
  baseline: checkout reference and pre-existing changes
  context_map: null # Explorer map when one exists; recipients reuse it
  dependencies: []
  constraints: [CTRL-01, CTRL-02, CTRL-03, PERF-01, TEST-01]
  relevant_skills: [technology-discovery, tdd]
  acceptance_criteria:
    - id: AC-01
      description: Respects the public pagination contract
    - id: AC-02
      description: Introduces no N+1 queries
  verification:
    - Contract and edge-case tests
    - Verifiable measurement or inspection of the queries
  approvals: []
```

```yaml
result:
  task_id: TASK-001
  status: completed # completed | failed | blocked | partial
  summary: Implementation and validation done
  modified_files: [] # fill in with the real files
  decisions: []
  evidence:
    - criterion: AC-01
      command: real command that was run
      exit_code: null # replace with the real result; null if not run
      outcome: not_run
      artifact: null
  deviations: []
  unresolved_issues: []
  known_limitations: []
```

These formats are proposed contracts; whoever implements them must validate required fields and states when using them as data. A worker's `completed` is not a global PASS. Never use example values as real evidence.

## TDD and review

The Test Engineer defines the behavior and runs RED; the Developer implements GREEN and REFACTOR; the tests are run again. For small changes, the Developer may own the whole cycle. Keep minimal evidence: command, exit code and the cause of the expected failure. An infrastructure error is not a valid RED. A pure refactor starts from green tests and preserves behavior. If TDD is not feasible, justify it and apply an alternative; never fake a history.

The Reviewer inspects the final diff and the contract context, independently of the author. If another agent modifies the code after the review, the approval is void for the affected changes. Classify findings:

| Severity | Criterion | Blocking |
|---|---|---|
| P0 | Data loss, serious vulnerability, critical failure | Yes |
| P1 | Bug, broken MUST rule, relevant regression | Yes |
| P2 | Maintainability problem or minor risk | Depending on impact/rule |
| P3 | Optional suggestion | No |

```yaml
finding:
  id: REV-001
  severity: P1
  rule: ERR-02
  category: error-handling
  location: src/example.ts:84
  evidence: The exception is caught and success is returned
  impact: The consumer believes the operation has completed
  recommendation: Propagate a meaningful error at the correct boundary
  blocking: true
```

Every reviewer and specialist opens its report with the same verdict block (`VERDICT: PASS|FAIL|INCONCLUSIVE` as the first line, then `SNAPSHOT`, `FINDINGS`, `MISSING EVIDENCE`), defined in [contracts](docs/contracts.md#verdict-block). The reviewer does not modify files. In a dispute, the Tech Lead asks for additional evidence; it never lowers a severity to close a task. The author fixes, the reviewer checks the fix and the affected gates are run again.

## Worktrees and integration

Use the shared checkout by default for TDD and dependent tasks. Use an isolated worktree for alternative implementations or independent write tasks. Before creating one, identify the exact branch or base, uncommitted changes, paths, permissions, integration strategy and cleanup. Never copy other people's changes implicitly. Do not parallelize tests that share mutable resources without isolation. Every session receives the full contract. Integrate only with the appropriate authorization, reviewing the diff and conflicts; run integration tests on the combined result. Never delete worktrees with pending changes. Merges that require commits follow the approval policy.

## Quality gate and delivery

Run the existing tools: build, tests, lint, type checking, static analysis, and architecture and security checks according to the stack. Do not impose new tools without approval; prefer an automatable rule over LLM judgment whenever possible. Compare against the baseline and record the command, the relevant output, the exit code and the criterion it covers. Do not rely only on coverage percentages or aggregate scores. A new failure blocks; a pre-existing one is documented and may prevent certifying the result. If a tool or environment is missing, declare NOT RUN and the reason; never present PASS when mandatory evidence is missing.

Final report:

```yaml
status: PASS # PASS | FAIL | INCONCLUSIVE | BLOCKED
decision_needed: # required when status is BLOCKED: question, options and consequence of each
delegations: [] # (role, task, snapshot); no repeats on the same snapshot without a reason
summary: result
acceptance: [] # criterion, status and evidence
changed_files: []
verification: [] # commands, results and what was not run
review: [] # findings and resolution
exceptions: [] # rule, justification and authorization
limitations: []
pending_actions: []
remote_push: false
```

Keep traceability without including secrets or copying sensitive data. Never create commits or pushes implicitly. The Definition of Done is in CONSTITUTION.md.
