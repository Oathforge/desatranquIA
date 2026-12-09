# Phase 7 regressions

English | [Español](README.es.md)

Static checks of the delegation protocol: the shared verdict block in the four reviewers, `Decision needed:` on every `BLOCKED`, and the delegation log. They read the profile and the contracts only; they use no model, no network and no provider quota.

```bash
python3 -B evaluations/phase7/protocol_profile.py -v
```

They verify that the instructions exist, not that a model follows them. That needs a real-model trial, which requires approval (see [phase 6](../phase6/README.md)).
