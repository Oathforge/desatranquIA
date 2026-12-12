---
name: desatranquia-dependency-review
description: Review manifest and lockfile changes, licenses and the justification of each new dependency, and require approval before anything is installed.
---

# Dependency review

1. Find every changed manifest and lockfile in the snapshot. List each added,
   removed or upgraded package, direct and transitive. A lockfile change with
   no manifest change, or the reverse, is a finding to explain.
2. Check each addition: the manifest and lockfile agree, the version is
   pinned or bounded as the project does elsewhere, the source is the usual
   registry (not a git URL, local path or unknown index), integrity hashes are
   present, and install or build scripts are inspected, not run.
3. Check the license of each addition against the project's own LICENSE.
   Missing, unknown or incompatible (for example copyleft in a permissive
   project) is a finding with the file and line. Do not claim a license you
   did not read in the snapshot; otherwise list it under missing evidence.
4. Require a justification per new dependency: the need, why the standard
   library or an existing dependency does not suffice, maintenance, and the
   transitive cost. Do not use the network for advisories; if no local data
   exists, report them as missing evidence rather than as clean (SEC-02).
5. Approve-and-wait (CTRL-01): an unapproved dependency, direct or intentionally
   introduced, is blocking. The implementer proposes it (name, version, license,
   need, alternatives) and does not install it or edit manifests or lockfiles.
   The Tech Lead reports `BLOCKED` with `Decision needed:` and waits. Only the
   approved version is installed afterwards, and the lockfile must match it.

Report each finding with location, evidence, impact and the rule (CTRL-01 or
SEC-02). Keep an unapproved dependency, a license conflict and missing
evidence as separate items.
