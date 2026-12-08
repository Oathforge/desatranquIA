# Pilot compatibility

English | [Español](compatibility.es.md)

Phase 0 check, 2026-11-28. "Documented" means what the official source describes; "observed" is limited to the stated environment and command. The documentation consulted is the current public edition: Context7 did not have an indexed edition for the two exact versions.

## Observed installation

| Check | Local result |
|---|---|
| `uname -sm`, `command -v opencode openchamber` | Linux x86_64; CLIs at `~/.opencode/bin/opencode` and `~/.bun/bin/openchamber`. |
| `opencode --version`, `opencode api get /api/info` | CLI and queried server: **2.4.2**. |
| `openchamber --version`, `openchamber status` | CLI **2.8.1** and an active local daemon; the status does not report the version of the daemon process. |
| `opencode debug paths`, `opencode debug config` | User configuration in `~/.config/opencode`; sources listed: its `opencode.jsonc`, its directory, `~/.config/openchamber/run/instances/<pid>/opencode.managed.json` and `~/.opencode`. There are existing plugins and MCP servers, and a managed layer that registers the OpenChamber control. That list has no local project document. Paths and structure were inspected without keeping sensitive values. |
| `opencode debug agents` | Seven built-in IDs in this checkout: `build`, `compaction`, `explore`, `general`, `plan`, `summary` and `title`. There were no agent files in the global directories inspected. Check for collisions again in the pilot before activating the profile. |
| `opencode api get /openapi.json` | V2 read operations for agents, skills, configuration sources and session instruction entries (the latter experimental). |
| `opencode api get /api/skill` in the current environment | `data` contains 11 entries, including `verification-planning` and `openchamber-extensions`. This proves enumeration with the current installation, not discovery of the local profile. |
| `tools.openchamber({action:"models.list"})` in Code Mode | `ok: true`, `schemaVersion: 1`. This session's catalog advertises `session.create`, `session.send`, `session.status` and `session.moveToWorktree`. Only the model query was run; it was also verified that `session.status` without a `sessionId` returns a usage error. Creation, moving and inheritance were not tested. |

## Configuration matrix

| Area | V1, migration reference | V2, 2.4.2 target | Level of verification |
|---|---|---|---|
| Configuration | `opencode.json(c)`; historical keys `agent`, `permission` and `tools`. | `opencode.json(c)` or `.opencode/opencode.json(c)`; `agents`, `permissions`, `instructions`. Sources are combined. The guide describes global and project sources and overrides; always inspect the effective list, including managed layers. | The probe listed the root JSON first and then the JSONC in `.opencode`. It did not verify which `default_agent` wins in a conflict. |
| Agents | Markdown with V1 fields; a translation to V2 is documented, with limitations. | `.opencode/agents/<id>.md`, with the body as the role's instructions; `mode: primary` or `subagent`, native frontmatter. | Local discovery of a `primary` agent confirmed. Invoking children pending. |
| Permissions | `permission` object per tool; `bash`, `task`. | Ordered `permissions` array with `action`, `resource`, `effect`; `shell`, `subagent`, `edit`, `read`, `skill`, `external_directory` and the actions of the exposed tools. The last match wins; the agent's rules are added to the common ones. Each child uses its own rules. | The isolated listing showed a common `shell: deny` and the agent's `edit: deny`. No tools were run to test denial, decision precedence or the child's permissions. |
| Constitution and instructions | `AGENTS.md` and `instructions` documented. | `AGENTS.md` is complemented by `instructions`; prefer `instructions: ["CONSTITUTION.md"]` directly. Entries may accumulate across sources; inspect global and local rules. | `instructions` was read in the declared source. Its effective delivery to the model, children or new sessions was not observed. |
| Skills | `SKILL.md` with `name` and `description`; historical mechanism compatible according to the guide. | `.opencode/skills/<id>/SKILL.md`; `skills` can declare additional directories; access is controlled with `skill`. | Managed enumeration confirmed for the existing skills. `--standalone` returned `data: []` for a synthetic skill, with and without Git, an explicit location and a directory in `skills`. The managed query targeted at the fixture did not list the marker either. A private `serve` server did not produce a successful query (`api --server` exited 1); that attempt does not diagnose discovery. |
| OpenChamber | Not checked and not a pilot target. | Optional integration. Use the native control only for visible sessions and worktrees when it exists and is authorized; internal delegation through OpenCode. | Tool active in this session; mutating actions and child visibility untested (Phase 5). |

V1 is kept as a reference, without a support commitment. Do not mix V1 and V2 permissions in the same agent. A listing of configuration, skills or agents is no substitute for an execution test.

## Reproducible discovery trial

Use a new temporary directory under `/tmp/opencode`, a temporary `HOME` and temporary `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME` and `XDG_STATE_HOME`. Inherit only the `PATH` needed for the CLI, without `OPENCODE_CONFIG` or credentials. The probes used Python's `tempfile.TemporaryDirectory`, cleaned up on close; no model was launched.

From that directory, prepare the following synthetic files:

- `opencode.json`: `{"default_agent":"build","instructions":["P0-RULES.md"]}`; `P0-RULES.md` with a text marker.
- `.opencode/opencode.jsonc`: `{"default_agent":"dta-p0-probe","permissions":[{"action":"shell","resource":"*","effect":"deny"}]}`.
- `.opencode/agents/dta-p0-probe.md`: body with a marker and frontmatter `description`, `mode: primary` and `permissions` with a rule `action: edit`, `resource: '*'`, `effect: deny`.
- `.opencode/skills/dta-p0-probe/SKILL.md`: body with a marker and frontmatter `name: dta-p0-probe` and `description`.

| Command run | Result |
|---|---|
| `opencode debug config --standalone` | Exit 0; returns both documents and their declared content, in the order described. |
| `opencode debug agents --standalone` | Exit 0; finds `dta-p0-probe` in `primary` mode and shows both `deny` rules. |
| `opencode api --standalone get /api/config` | Exit 0; returns a list of sources, not a final configuration object. The first verifier, which expected an object, failed. |
| `opencode api --standalone get /api/skill` | Exit 0; marker absent from `data`. The check that required the marker failed. An explicit `location[directory]` was confirmed in the response, but did not change the result. |

To repeat a per-directory query against a specific instance, check its `/openapi.json` first. In 2.4.2, `GET /api/skill` and `GET /api/agent` accept `location[directory]` and return `{ location, data }`. Filter the response before recording it: the catalog includes skill content and agents may include instructions.

## Phase 1 update

2026-11-29: the private server requires authentication even on loopback. With ephemeral credentials and after initializing sessions, `GET /api/skill` did list the synthetic skill in `.opencode/skills/`. The exact cause of the empty listing in Phase 0 has not been isolated, and activating skills as a tool has not been tested. See the [local pilot](local-pilot.md).

## Official sources

- OpenCode: [V2 index](https://opencode.ai/docs/), [configuration](https://opencode.ai/docs/config/), [agents](https://opencode.ai/docs/agents/), [permissions](https://opencode.ai/docs/permissions/), [instructions](https://opencode.ai/docs/instructions/), [skills](https://opencode.ai/docs/skills/), [V1 → V2 migration](https://opencode.ai/docs/migrate-v1/), [V1 configuration](https://opencode.ai/v1/docs/config/).
- OpenChamber: [Agent Control Tool](https://docs.openchamber.dev/agent-control-tool/), [Worktree Sessions](https://docs.openchamber.dev/worktrees/), [control contract](https://github.com/openchamber/openchamber/blob/main/packages/web/server/lib/openchamber-control/DOCUMENTATION.md). Check operations and parameters against the local catalog, not against examples from `main`.
