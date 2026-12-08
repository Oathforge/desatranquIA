---
name: desatranquia-feature-development
description: Turn an authorized feature into verifiable acceptance criteria, a focused implementation and an evidence-based handoff.
---

# Feature development

1. Confirm the affected contract, scope, exclusions and acceptance criteria with the Tech Lead. Cover relevant edge cases and failure paths. Escalate incompatible changes or new dependencies before implementation (CTRL-01, CTRL-03).
2. Use `desatranquia-technology-discovery` when the stack or checks are unknown. Reuse existing interfaces and project conventions (CODE-03). Keep unrelated cleanup out of the feature.
3. Use `desatranquia-tdd` for the behavior change. Connect the RED/GREEN evidence to the acceptance criteria, or report why the cycle could not be run (TEST-01, TEST-04, TEST-07).
4. Send the Tech Lead the focused diff, check outcomes, contract impacts and unresolved risks for independent review and the delivery decision.
