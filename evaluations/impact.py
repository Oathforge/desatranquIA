"""List the real-model cases affected by the changes since a Git ref.

A case depends on the files every case loads, on the agent file of each role it may
use, on the skills those roles may load (read from their frontmatter) and on its
harness. A change to any of them selects the case.
"""

import argparse
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
PROFILE = "profiles/local-v2"
SKILL = re.compile(r"\{action: skill, resource: ([a-z-]+), effect: allow\}")


def manifest(root=ROOT):
    return json.loads((root / "evaluations" / "cases.json").read_text())


def profile_files(data, case, root=ROOT):
    """Profile and Constitution files whose content can change the result of a case."""
    agents = {path for path in data["always"] if "/agents/" in path}
    agents |= {f"{PROFILE}/agents/desatranquia-{role}.md" for role in data["cases"][case]["roles"]}
    skills = {f"{PROFILE}/skills/{name}/SKILL.md"
              for agent in agents for name in SKILL.findall((root / agent).read_text())}
    return set(data["always"]) | agents | skills


def dependencies(data, case, root=ROOT):
    harness = data["harnesses"][data["cases"][case]["harness"]]["files"]
    return profile_files(data, case, root) | set(harness)


def depends_on(dependency, changed):
    return changed == dependency or changed.startswith(dependency + "/")


def affected(data, changed, root=ROOT):
    """Return the affected cases and the profile files that no automated case reaches."""
    needs = {case: dependencies(data, case, root) for case in data["cases"]}
    cases = [case for case, needed in needs.items()
             if any(depends_on(item, path) for item in needed for path in changed)]
    uncovered = sorted(path for path in changed if path.startswith(PROFILE + "/")
                       and not any(path in needed for needed in needs.values()))
    return cases, uncovered


def changed_since(ref, root=ROOT):
    """Committed, staged, unstaged and untracked paths that differ from the ref."""
    def git(*args):
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              check=True).stdout.splitlines()

    return sorted(set(git("diff", "--name-only", "--no-renames", ref, "--"))
                  | set(git("ls-files", "--others", "--exclude-standard")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", required=True, help="Git ref of the last validated state")
    args = parser.parse_args()
    cases, uncovered = affected(manifest(), changed_since(args.since))
    print("Affected cases:", " ".join(cases) or "none")
    for path in uncovered:
        print("No automated case covers:", path)
