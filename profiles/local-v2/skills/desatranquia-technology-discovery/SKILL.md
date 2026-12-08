---
name: desatranquia-technology-discovery
description: Identify the checkout baseline, stack and verified project commands before making engineering changes.
---

# Technology discovery

1. Identify the checkout, user changes and applicable instructions.
2. Identify the affected module from manifests, lockfiles, wrappers, CI and
   nearby code. Separate declared targets, resolved versions and locally
   observed tool versions; cite sources and label unverified values (CODE-03).
3. Locate normal build, test and lint entry points. Inspect scripts before
   running them, and verify API availability against the applicable versions.
   Distinguish repository commands from actual executions and report blockers
   (TEST-07). Do not install anything to fill an inventory gap (CTRL-01).
4. If the task needs technical guidance, choose only a relevant skill from
   the role's available catalog after matching scope and versions. Load it
   with `skill` and check the returned content; follow existing project
   conventions, the Constitution and permissions if guidance conflicts
   (CTRL-07). If absent or denied, use checked local sources or report the gap.
5. Report baseline, component, versions and sources, available checks,
   technical skill used (if any) and limitations.
