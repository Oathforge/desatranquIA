---
name: desatranquia-code-review
description: Use after implementation or when asked for an independent review of a stable patch. Investigate contract regressions, weakened tests, out-of-scope edits, and blocking defects.
---

# Code review

1. Establish the candidate, baseline, allowed scope and observable contract.
   Read the actual diff with enough caller and test context to verify claims.
   Request missing material evidence from the Tech Lead.
2. Follow affected behavior from entry point to caller. Compare success,
   boundary values and failure paths when relevant. Check whether tests reach
   those paths and assert the public result. A missing or weakened assertion
   and a demonstrated production defect are separate findings.
3. Decide what the evidence supports:
   - **Demonstrated defect:** cite the path or output and explain who sees
     what incorrect result. For a blocking constitutional violation, cite
     the rule that directly describes it.
   - **Unverified concern:** name the missing fact or check and why it matters.
     If it is required evidence, withhold PASS.
   - **Optional improvement:** explain the benefit without treating it as a
     release blocker.

### Example: the same value, two different outcomes

- A lookup fails, the handler catches the error and returns `0` as success.
  The caller cannot tell that the result was never obtained. Report that
  failure path as blocking (`ERR-02`: false success), whether or not a
  regression test is missing.
- A lookup succeeds with no matches and returns `0`; a failed lookup still
  signals failure through the contract. The empty result is valid. If the
  failure contract cannot be established, report the evidence gap rather than
  assuming the value proves a defect.

Return the reviewed snapshot and verdict, then findings in severity order
with location, evidence, impact, blocking status and a focused correction.
State what was verified and which required checks are still missing.
