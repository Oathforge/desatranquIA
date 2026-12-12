# Operating contracts

English | [Español](contracts.es.md)

Use the following fields as a template. The [Constitution](../CONSTITUTION.md#definition-of-done) holds the canonical Definition of Done, and [WORKFLOWS.md](../WORKFLOWS.md) the coordination and severity rules.

## Delegation

- **Task:** ID, responsible role, goal and exact baseline (checkout, previous changes and test status).
- **Scope:** authorized write paths, exclusions and a single owner per set of files. State explicitly when the task is read-only.
- **Constraints:** IDs of the applicable rules, references, dependencies, approvals granted and escalation conditions.
- **Context:** the Explorer's context map, when one exists, passed verbatim (`context_map`). Recipients reuse it and verify only the facts their task depends on.
- **Acceptance:** criteria with an identifier, expected result and verification method.
- **Response:** status (`completed`, `failed`, `blocked` or `partial`), changes, decisions, evidence per criterion, deviations and pending work. `completed` is not the same as `PASS`.

### Context map

The Explorer answers the Tech Lead with this map. It is not a verdict: the first line is `CONTEXT MAP`, and it never starts with `PASS`, `FAIL`, `BLOCKED` or `INCONCLUSIVE`. The Explorer is read-only, so the checkout state is provided by the Tech Lead and a command it identified is reported as not run.

```
CONTEXT MAP
SCOPE: <question and paths inspected>
CHECKOUT: <state provided by the Tech Lead, or not observed>
STACK: <component; declared / resolved / observed versions, each with its source>
AFFECTED FILES: <path - reason>
TESTS: <test locations and framework>
BASELINE COMMAND: <command - source - identified, not run>
BUILD AND CI: <scripts and pipelines>
DEPENDENCIES: <manifests, lockfiles, license>
RISKS: <risk - evidence - suggested specialist, or none>
UNKNOWNS: <what could not be determined>
```

## Independent review

- **Input:** a concrete diff or snapshot, the baseline, the contract, the criteria and the implementer's results.
- **Finding:** ID, severity P0–P3, location, evidence, impact, proposed fix and whether it blocks (`blocking: yes|no`). For a blocking violation, cite the constitutional rule that describes it directly.
- **Output:** the verdict block below. Do not edit. If the diff changes, review the affected parts again.

### Verdict block

The Code Reviewer, Performance Reviewer, Security Reviewer and Architect start their report with the same block. The verdict is the first line, so the Tech Lead reads every verdict in one format. The labels stay in English.

```
VERDICT: PASS | FAIL | INCONCLUSIVE
SNAPSHOT: <diff, commit or file state that was reviewed>
FINDINGS:
- <ID> <P0–P3> <location> — rule: <rule ID or none> — blocking: yes|no
  evidence: <what was observed>
  impact: <observable effect>
  fix: <proposed correction>
MISSING EVIDENCE: <verifications that were not possible, or none>
```

- `PASS` requires no blocking finding and no missing required evidence. A blocker gives `FAIL`; missing required evidence gives `INCONCLUSIVE`. Keep a demonstrated defect separate from missing evidence.
- The Architect adds `RECOMMENDATION` and `ALTERNATIVES` before `FINDINGS`; the Security Reviewer redacts sensitive values in `evidence`.
- A review without findings writes `FINDINGS: none`.

## Gate and delivery

- **Verdict:** `PASS`, `FAIL`, `INCONCLUSIVE` or `BLOCKED`; state the changes and the acceptance status per criterion.
- **`BLOCKED`:** always add `Decision needed:` with the concrete question for the user, the options and the consequence of each. A `BLOCKED` without it is incomplete.
- **Delegation log:** list each delegation as `(role, task, snapshot)`. Do not repeat one on the same snapshot unless the report states why: the snapshot changed, or the previous run failed for infrastructure reasons.
- **Evidence:** command, environment and a reference to the result; include the exit code if it was run. Distinguish failures caused by the change, baseline failures and tests that were not run.
- **Closure:** check the agent's result against the candidate and the verifications. Keep every pending blocker with its location, impact and applicable rule; distinguish it from missing evidence. Apply the Definition of Done before granting `PASS`. The user keeps the decisions on dependencies, commits and publication.
