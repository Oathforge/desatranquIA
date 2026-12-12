---
name: desatranquia-ci-build
description: Review pipelines, build scripts, caching, secrets in CI and reproducibility in an authorized snapshot.
---

# CI and build review

1. Identify the pipeline files, build scripts and the events that trigger
   them. Inspect scripts before trusting them; do not run them.
2. Permissions and triggers: the token has the least privilege the job needs.
   A trigger that runs untrusted code with secrets or write access (for
   example `pull_request_target` checking out the pull request head) is
   blocking (SEC-01).
3. Supply chain: third-party actions, images and tools are pinned to a
   commit or digest, not a moving tag. Downloads are verified.
4. Secrets: never echoed, interpolated into commands that log them, written
   to artifacts or exposed to forks (LOG-01, SEC-01). Redact values in the
   report.
5. Caching and reproducibility: cache keys include the lockfile hash;
   a cache is not shared across trust boundaries; installs use the lockfile
   strictly; toolchain versions are pinned; the build does not depend on
   the time, the network at run time or unpinned inputs.
6. Scope: no new tools, no publish or deploy step added, and no automatic
   push (CTRL-01, CTRL-02, CTRL-03).

Report each finding with location, evidence, impact and rule. Separate a
demonstrated defect from a risk and from a check that could not be made.
