---
name: desatranquia-tdd
description: Establish RED from the intended assertion, then verify GREEN and behavior-preserving refactoring.
---

# TDD

1. Translate the contract into an observable regression and useful edge cases.
2. Run the smallest check before the fix. Record exit code and the expected
   assertion failure. Fix the setup or escalate if the test did not run.
3. Implement the smallest fix. Run the same test to establish GREEN without
   weakening it, then execute the relevant suite.
4. Refactor only with a concrete benefit and rerun the checks. If no refactor
   is warranted, say why. Record exact commands and results.
