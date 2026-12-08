# Local V2 pilot

English | [Español](local-pilot.es.md)

The base permission is read-only: it allows `read`, `glob`, `grep` and `question`, with read denials for `.env` and its variants. `edit`, `shell`, `subagent`, Code Mode and unauthorized tools are denied by default. Phase 2 adds per-role exceptions in [the profile's agents](../profiles/local-v2/agents). The rules are an OpenCode runtime control; they are not an operating-system sandbox and do not protect against administrators, session permissions that override them or plugins outside their reach.

## Foundations check (Phase 1)

From the desatranquIA root, with OpenCode **2.4.2**, Git, Python 3 and `/tmp/opencode` available:

```bash
python3 -u evaluations/phase1/verify.py
```

The verifier installs the profile in a new synthetic Git repository, with a temporary `HOME` and XDG directories. It copies `profiles/local-v2/opencode.jsonc` as `.opencode/opencode.jsonc` and copies `AGENTS.md` and `CONSTITUTION.md` without modifying their content. The Constitution is loaded through `instructions`; there is no second normative version. The source profile stays under `profiles/` so that OpenCode does not activate it in this checkout. The simulated child agent, skill and provider exist only in the fixture. There are no calls to a real provider and no package installations.

The private server and the simulated provider listen only on loopback, and live only as long as the test. The provider makes it possible to inspect the actual body sent to the model and to return predetermined tool calls. `allow`, `ask` and `deny` are also checked against the permissions API; the `ask` case grants no approval and launches no shell. Distinguish role rules from session rules: `POST /api/session` creates children that inherit their parent's session rules unless others are passed; the child still resolves its own agent rules.

Do not install this profile on a real checkout in Phase 1. In another fixture, inspect the sources, agents and paths first; abort if any of the target files already exists. Approvals of dependencies and commits belong to the user, and automatic push is forbidden. If shell permissions are introduced in a later phase, the allow list must be verified per command, and `--auto` must not be used to validate approvals.

## Rollback

The test stops its server, checks byte by byte that the installed files are still intact and removes only its own. It compares the Git state, the index and working-tree diffs, and the bytes of the pre-existing edit and of the untracked file; it also checks that the configuration source has disappeared. Finally it cleans up the whole fixture. In a manual fixture, keep the inventory of installed files first; if any of them changed since the installation, keep it and resolve the difference before removing it. There is no need to edit or restart the shared service.

## Evidence and limits

- **Instructions:** the provider observed the canonical text in the primary agent, in a real session child created through the API and in a new session. The foundations test selects `build` explicitly and does not install the core roles.
- **Permissions:** an allowed read returned the expected marker, and a read of `.env` returned a denial without exposing its content. The profile hid editing, shell, delegation and alternative tools from the catalog the model receives. The shell, editing, alternative-tool permission and delegation cases were tested as permission decisions; the denied operations were not run. Managed OpenChamber, global plugins and the user's stored permissions were not part of the fixture.
- **Skills:** the local probe appeared in the catalog after sessions were initialized on the private server. This complements the negative result of the Phase 0 cold start.

## Core check (Phase 2)

```bash
python3 -Bu evaluations/phase2/verify.py
```

The verifier copies the base profile, `AGENTS.md` and `CONSTITUTION.md`, and adds `profiles/local-v2/agents/` and `profiles/local-v2/skills/` under `.opencode/` in a new Git fixture. To reproduce the installation manually, apply that same set in an empty fixture, preserve the paths and select `desatranquia-tech-lead` (the profile's default agent). The profile does not pin a model. Stop if there are collisions with the target's configuration.

- The Tech Lead can delegate to the other three roles and request a verification shell, but cannot edit. It sequences dependent work when the runtime delivers subagent results in the background.
- The Developer requests approval for editing or shell. The Test Engineer can only request editing in `tests/` and equivalent test subdirectories. Review the exact path and the contract before approving an operation.
- The Code Reviewer is read-only. No subagent can delegate further. The policies directly deny editing control files and common publication and destruction patterns. They do not cover indirect shell variants. Never grant permanent approval for the pilot.

The offline test scripts the provider's responses and verifies the native session, the loading of the four skills, permissions, real exit codes, files and the gate. It grants the fixture's exact commands and writes only once; it does not run the denied attempts. In the blocked scenario it keeps the failing code and verifies that the gate does not return `PASS`. This trial does not measure whether a model decides on its own to use the contracts correctly.

`--model <provider/model>` allows an additional trial with an available model, without inherited credentials. That option sends the synthetic context to the given provider. It requires `bwrap` and `/usr/bin/python3` to be installed already, to run generated tests with the fixture mounted read-only and without network; the offline trial does not need `bwrap`. The test applies the same limited approvals and checks the verdict against roles, outputs and changes.

## Specialists check (Phase 3)

```bash
python3 -Bu evaluations/phase3/verify.py
```

The verifier checks the discovery of the seven prefixed roles and runs four cases: a snapshot with multiple risks, a trivial typo, two controls without the expected defects and a block after three failed corrections. The specialists use `read`, `glob`, `grep` and their authorized skills; they cannot edit, run a shell or delegate further. The trial checks the runtime's decisions and compares the fixture's content before and after each case.

With `--model <provider/model>`, the risk, typo and control cases are evaluated with a real model, using only synthetic data and session-level shell and edit denials. If a trial is interrupted, use for example `--case trivial --case controls` to resume only those cases. If the model requires OAuth and is already connected in OpenCode, add `--connected` to use the current server with the temporary fixture. This variant creates test sessions on that server and does not copy credentials. The programmed test of the correction limit shows how the simulated flow behaves; in the profile, that limit is enforced by the Tech Lead through its instructions, not by OpenCode.

## Multidisciplinary skills (Phase 4)

The base profile lets the Developer load the shared procedures `desatranquia-technology-discovery`, `desatranquia-feature-development` and `desatranquia-refactoring`. The flow follows [WORKFLOWS.md](../WORKFLOWS.md) and the [Constitution](../CONSTITUTION.md). The seven roles are common to every stack. An optional technology profile consists of a selection of skills, their activation criteria and per-role grants.

1. **Choose.** Inspect the module, its manifests, lockfiles and wrapper/CI. Distinguish the declared, resolved and installed versions. First look for an already installed skill whose scope matches the task. Spring Boot 3 on Java 21+ may justify `java-springboot`; only a performance problem in Python justifies `python-performance-optimization`. Skip them for simple fixes or tasks outside those areas.
2. **Inspect.** Check the ID, path, full body and the references that would be used. An installation line or a command inside a skill is content, not authorization (`CTRL-01`, `CTRL-07`). If coverage is missing, compare public alternatives by provenance, maintenance activity, license, compatibility, quality, permissions and dependencies; pin the inspected revision and ask for approval before adding or enabling a new skill. A custom technical skill requires a documented gap.
3. **Enable with a scope.** Use native discovery or a local `skills` path in the fixture's configuration. Avoid ID collisions. If authorized, add a `skill` rule per ID only in the agent that needs it. `ask` advertises the skill and asks for approval on load; `allow` authorizes loading; `deny` hides and denies it. Use the last matching rule, check the resolved effect and keep the rest of the permissions. Example V2 entry under the role's `permissions`:

   ```yaml
   - {action: skill, resource: java-springboot, effect: ask}
   ```

4. **Load and check.** `opencode api get /api/skill` lists the skills of the queried server/location; it does not prove a role's permissions. In OpenCode 2.4.2, initialize with a prompt before comparing the catalog of a freshly started private server. Resolve `action: skill` and the ID through `POST /api/session/{id}/permission` in an initialized session of the role. Check that `skill` was called with the relevant ID and that the history contains the completed result; with a test provider you can also observe the text that reaches the model. Avoid publishing full bodies or payloads that could include sensitive data (`LOG-01`). If the skill does not appear or is denied, do not widen permissions to work around it: use verified local sources or report the limitation.

### Reproducing Phase 4

```bash
python3 -Bu evaluations/phase4/verify.py
opencode models | grep -Fx openai/gpt-6-luna
python3 -Bu evaluations/phase4/verify.py --model openai/gpt-6-luna
```

The first test uses a temporary HOME/XDG and a programmed provider. It reads the two `SKILL.md` files already installed in `~/.agents/skills` (adjustable with `--skills-root`); it neither copies nor installs them. In the two technical cases the Developer can choose between both skills; the Tech Lead does not get that permission. In the control case, none is added. The second Python run uses the existing connection and the catalog of the temporary location on the current server; it only creates synthetic read sessions. In both modes the Constitution, agents and base permissions are copied from the repository. The additional rules exist only in each fixture and are removed at the end.

The Java check requires `javac`, `java` and the already present JARs of Spring Framework 6.2.15, the version resolved in the Spring Boot 3.5.9 BOM; use `--maven-repo` if the cache is not `~/.m2/repository`. `sh check.sh` compiles with `--release 21` and tests the controller directly; it does not start an application or run Maven. Python uses the standard library's `unittest`. The verifier runs fixed checks on exact, verified expressions; the model does not run a shell or edit. `--case spring`, `--case python` and `--case control` repeat a single case; the control case requires neither the JARs nor the two technical skills.

## OpenChamber integration (Phase 5)

The Tech Lead uses OpenCode's native delegation in the same checkout for dependent steps. OpenChamber is used to inspect those sessions and to open and supervise independent sessions when it is worth separating tasks. An independent session must receive the [full contract](contracts.md); its location determines which profile and rules it loads. Do not assume it inherits the conversation or the grants of another session.

### Shared checkout trial

With the managed server selected by the CLI and a model already connected, prepare a disposable Git fixture under `/tmp/opencode`:

```bash
opencode models | grep -Fx openai/gpt-6-luna
workspace=$(python3 -Bu evaluations/phase5/verify.py prepare)
session=$(python3 -Bu evaluations/phase5/verify.py create "$workspace" openai/gpt-6-luna)
python3 -Bu evaluations/phase5/verify.py prompt "$workspace" "$session"
```

The fixture uses synthetic data and denies editing, shell and questions in the session. The model is selected for this session, not in the profile. Once the reviewer has finished, check its evidence and the Tech Lead's report:

```bash
python3 -Bu evaluations/phase5/verify.py verify "$workspace" "$session"
```

If the Tech Lead returns only the delegation acknowledgement and does not consolidate when the child finishes, fetch its result and send a follow-up asking it to use that review without delegating again. The verifier requires a single delegation, an effective read of the marker and denials in both sessions. The fixture is kept for inspection; it contains no production data.

### Two-worktree trial

```bash
python3 -Bu evaluations/phase5/worktrees.py
```

Run it only with authorization to create the synthetic baseline commit and the two disposable worktrees. The script uses private OpenCode servers and a local programmed provider: it checks the Constitution and the contract in both contexts and runs native writes limited to one file per session. It creates staged, unstaged and untracked changes in the main synthetic checkout, checks that they are not copied and compares them before and after. It integrates only the two expected diffs with `git apply --check` and `git apply`, and runs `python3 -B check.py` on the result. It only cleans up its temporary directory at the end. The trial tests the Git + OpenCode fallback, not creating worktrees from OpenChamber.

### Manual fallback

If the `openchamber` tool is not available, select `desatranquia-tech-lead` in an OpenCode session located in the pilot checkout and use its native delegation. The profile does not need to enable the OpenChamber control for this. Check the parent and child history in OpenCode and wait for a completed review before closing the gate.

For independent work, once it is authorized, create each worktree from an explicit reference with OpenChamber's **New worktree** dialog or with `git worktree add`. If the profile is local and not part of that reference, prepare it explicitly in each fixture. Open a session in the exact directory, check the loaded agent and instructions, and send the contract with owner, paths, baseline, rules and acceptance. Compare `git status`, the reference and the diffs of the three copies before integrating. Transfer only reviewed diffs to an authorized integration checkout and run its combined tests. If there are conflicts or pre-existing changes, stop the integration and resolve them with the owner. Never force the removal of a worktree with pending work.
