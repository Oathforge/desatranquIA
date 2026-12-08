---
name: desatranquia-bug-fixing
description: Reproduce a defect, isolate its cause, and fix it without widening the scope.
---

# Bug fixing

1. Identify expected and actual behavior and the smallest safe reproduction.
2. Trace the failure to evidence in the normal entry point and relevant
   boundaries. Separate symptoms from root cause and existing unrelated issues.
3. Establish the regression using `desatranquia-tdd` or document why it is
   blocked. Preserve the public contract unless a change is approved.
4. Verify the final diff, regression and relevant suite; report cause,
   verification results and any remaining limitations.
