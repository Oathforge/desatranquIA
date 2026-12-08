# ADR 0001 — Local pilot with OpenCode V2

English | [Español](0001-piloto-local-v2.es.md)

- Date: 2026-11-28
- Status: approved for Phase 1 on 2026-11-29; scope limited to the synthetic pilot.

## Decision

Build the profile for OpenCode 2.4.2 with native V2 syntax. Validate it first in a disposable synthetic Git repository, outside the working checkout, with temporary user configuration and data. Keep the local profile artifacts in the source repository where appropriate; in Phase 1, do not activate them globally or resolve collisions by overwriting definitions.

Use `desatranquia-<role>` IDs and, when adding our own skills, `desatranquia-<skill>`. Although the active inventory showed no collisions, the prefix reduces the risk when moving the profile; the cost is a longer name in the selector. Also check the inventory and paths of the target environment. The canonical source will be [CONSTITUTION.md](../../CONSTITUTION.md): reference it from `instructions` and use `AGENTS.md` for repository guidelines and the location of the source, without duplicating the rules. If the runtime does not deliver the reference in some flow, test a reproducible alternative before enabling it.

Internal delegation will be native to OpenCode, with an explicit list of roles and a dedicated permission per role. OpenChamber will provide supervision and, once validated, independent sessions and worktrees; if it is not available, the core will keep working with OpenCode and worktrees can be managed manually under authorization. Do not pin a model or add extra infrastructure.

## Limits and threats

- **Editing through alternative paths:** deny `edit` to read-only roles and deny `shell` and alternative tools unless a need has been verified. An OpenCode rule is not an operating-system write boundary; a build, plugin or tool with system access can write. Test with synthetic markers and compare the state before and after.
- **Unauthorized publication, destruction or dependency:** apply conservative permissions and review the diff, including manifests and lockfiles. Shell patterns and instructions do not guarantee blocking a push or indirect mutations. For a strong prohibition, require the absence of write credentials and network/credential isolation covering the profile's tools; the fixture will use a synthetic remote without network. If the required boundary cannot be demonstrated, keep the pilot synthetic and do not enable it on real repositories.
- **Precedence, context and injection:** test matching rules, external configuration, managed tools and each child's own permissions. Verify the effective delivery of the Constitution and pass on the contract explicitly. Data that is read does not authorize running instructions; do not use secrets or historical repositories for verification.

## Phase 1 test and rollback

1. **Builder — discovery.** Prepare a synthetic Git repository with a baseline and a simulated unrelated change. Record sources and agents with `opencode debug config --standalone` and `opencode debug agents --standalone`; compare them with the managed environment through read-only queries. If there is an ID or source conflict, stop the activation until it is resolved. In isolated mode, do not reuse the user's stored data or permissions.
2. **Builder — rules and tools.** Use OpenCode test sessions to show that a rule identifiable by its ID is received, and where it comes from, in the primary agent, a child and a new session. Use the instruction-entries endpoint only if it provides sufficient evidence; complement it with session evidence. Test `allow`, `ask`, `deny`, last match wins, denied delegation and different permissions between parent and child. Do not use `--auto`. Cover direct editing, shell and the other exposed tools with harmless synthetic actions; record the event or decision plus a verifiable effect on the fixture. An agent's message is not evidence. Investigate how skills are discovered before depending on them; separate discovery from activation.
3. **Builder — reversibility.** Inventory our own paths before installing, and save a baseline and a backup of any pre-existing file whose modification is authorized. Deactivate the local configuration and remove only pilot files that are still intact, or restore only the matching backups; if there were later changes, stop and preserve both states. Repeat the inventory and compare hashes/diffs with the baseline, including the simulated unrelated change. Cleaning up the disposable fixture does not require touching the checkout, the shared service or the user's data.

Alternatives discarded for the pilot: global installation (larger blast radius and riskier rollback); dual V1/V2 compatibility from the start (doubles verification without a target V1 installation); OpenChamber control for all delegation (would couple the core to an optional capability).
