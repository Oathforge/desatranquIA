---
name: desatranquia-refactoring
description: Improve code structure in small verified steps while preserving observable behavior.
---

# Refactoring

1. Name the concrete design problem and the behavior to preserve, including public contracts, error semantics and relevant side effects. Confirm editable boundaries (CODE-05, CTRL-03).
2. Run the smallest relevant baseline checks. Where coverage is insufficient, add characterization tests within the approved scope. Report blocked or failing baselines separately (TEST-03, TEST-07).
3. Make small transformations using existing idioms (CODE-03). Re-run the same checks after each coherent step. If the intended result requires changing behavior, escalate and handle it separately through the feature or bug workflow.
4. Report before/after commands and outcomes, preserved contracts and any unverified behavior for review.
