"""Install or remove the local desatranquIA profile on Linux (Python standard library)."""

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profiles/local-v2"
STATE = ".desatranquia-local"
CONFIG = Path(".opencode/opencode.jsonc")
CLAUDE_CONFIG = Path(".claude/settings.json")
CLAUDE_RULES = Path(".claude/rules/desatranquia-constitution.md")
CONFIGS = (CONFIG, CLAUDE_CONFIG)
CONSTITUTION = Path("CONSTITUTION.md")
FILE_MODE = 0o644
AGENT_CHOICES = ("opencode", "claude-code")
DEFAULT_AGENTS = ("opencode",)
LABELS = {"opencode": "OpenCode", "claude-code": "Claude Code"}
ROOT_DIRECTORY = {"opencode": ".opencode", "claude-code": ".claude"}
ARTIFACT = re.compile(r"\.(?:opencode|claude)/(agents/desatranquia-[a-z-]+\.md|skills/desatranquia-[a-z-]+/SKILL\.md)")
RULE = re.compile(r"\{action:\s*([\w*]+),\s*resource:\s*(.+?),\s*effect:\s*(\w+)\s*\}")
# Claude Code paths that replace OpenCode's own configuration locations in deny policies.
CLAUDE_PATHS = {".opencode/*": (".claude/**", "CLAUDE.md"),
                "opencode.json*": (".claude/settings.json", ".claude/settings.local.json")}


class InstallError(Exception):
    pass


def profile_sources():
    files = {
        source.relative_to(PROFILE): source
        for pattern in ("agents/desatranquia-*.md", "skills/desatranquia-*/SKILL.md")
        for source in sorted(PROFILE.glob(pattern))
    }
    if not any(path.parts[0] == "agents" for path in files) or not any(
        path.parts[0] == "skills" for path in files
    ):
        raise InstallError("El paquete no incluye agentes y skills.")
    return files


def parse_agent(text):
    match = re.fullmatch(r"---\n(.*?)\n---\n(.*)", text, re.S)
    description = match and re.search(r"^description:\s*(.+)$", match.group(1), re.M)
    if not description:
        raise InstallError("Frontmatter de agente inválido en el perfil.")
    rules = [(action, resource.strip().strip("\"'"), effect)
             for action, resource, effect in RULE.findall(match.group(1))]
    return description.group(1).strip(), rules, match.group(2)


def claude_agent(name, text):
    """Translate a profile agent (OpenCode V2 frontmatter) into a Claude Code subagent."""
    description, rules, body = parse_agent(text)
    live = [(action, resource) for action, resource, effect in rules if effect != "deny"]
    tools = ["Read", "Grep", "Glob"]
    if any(action == "edit" for action, _ in live):
        tools += ["Edit", "Write"]
    if any(action == "shell" for action, _ in live):
        tools.append("Bash")
    subagents = [resource for action, resource in live if action == "subagent"]
    if subagents:
        tools.append("Agent(" + ", ".join(subagents) + ")")
    skills = [resource for action, resource in live if action == "skill"]
    header = ["---", f"name: {name}", f"description: {json.dumps(description)}", "tools: " + ", ".join(tools)]
    if skills:
        header += ["skills:", *(f"  - {skill}" for skill in skills)]
    text = "\n".join([*header, "---"]) + "\n"
    scopes = [resource for action, resource in live if action == "edit" and resource != "*"]
    if scopes:  # Claude Code cannot scope a subagent's Edit tool by path: state it in the prompt.
        text += "\nEdit only files matching: " + ", ".join(f"`{scope}`" for scope in scopes) + ".\n"
    return (text + body).encode()


def claude_deny_rules():
    """Derive Claude Code deny rules from the OpenCode policies of the profile."""
    lines = [line for line in (PROFILE / CONFIG.name).read_text().splitlines()
             if not line.lstrip().startswith("//")]
    config = json.loads("\n".join(lines))
    deny = []
    for policy in config["policies"]:
        if policy["effect"] != "deny":
            continue
        kind, _, pattern = policy["resource"].partition(":")
        if kind == "edit":
            for path in CLAUDE_PATHS.get(pattern, (pattern,)):
                deny.append(f"Edit({'**/' + path if path.startswith('*') else path})")
        elif kind == "shell":
            command = pattern[:-1].rstrip() if pattern.endswith("*") else pattern
            deny += [f"Bash({command})", f"Bash({command} *)"]
    for permission in config["permissions"]:
        if permission["action"] == "read" and permission["effect"] == "deny":
            deny.append(f"Read(**/{permission['resource']})")
    return config["default_agent"], list(dict.fromkeys(deny))


def claude_settings():
    default_agent, deny = claude_deny_rules()
    settings = {"$schema": "https://json.schemastore.org/claude-code-settings.json",
                "agent": default_agent, "permissions": {"deny": deny}}
    return (json.dumps(settings, indent=2) + "\n").encode()


def source_files(agents=DEFAULT_AGENTS):
    sources = profile_sources()
    files = {}
    if "opencode" in agents:
        for path, source in sources.items():
            files[Path(".opencode") / path] = source.read_bytes()
    if "claude-code" in agents:
        for path, source in sources.items():
            data = claude_agent(source.stem, source.read_text()) if path.parts[0] == "agents" else source.read_bytes()
            files[Path(".claude") / path] = data
        files[CLAUDE_RULES] = (ROOT / CONSTITUTION).read_bytes()
    # Publish runtime configuration only after its prerequisites are in place.
    if "opencode" in agents:
        files[CONSTITUTION] = (ROOT / CONSTITUTION).read_bytes()
        files[CONFIG] = (PROFILE / CONFIG.name).read_bytes()
    if "claude-code" in agents:
        files[CLAUDE_CONFIG] = claude_settings()
    return files


def required_paths(agents):
    required = set()
    if "opencode" in agents:
        required |= {CONSTITUTION, CONFIG}
    if "claude-code" in agents:
        required |= {CLAUDE_RULES, CLAUDE_CONFIG}
    return required


def parse_agents(value):
    names = [name.strip() for name in value.split(",") if name.strip()]
    if "all" in names:
        names = list(AGENT_CHOICES)
    unknown = [name for name in names if name not in AGENT_CHOICES]
    if unknown or not names:
        raise InstallError(f"Agentes no válidos: {', '.join(unknown) or '(ninguno)'}. "
                           f"Opciones: {', '.join(AGENT_CHOICES)}, all.")
    return tuple(name for name in AGENT_CHOICES if name in names)


def prompt_agents():
    print("¿Para qué agentes de código quieres instalar el perfil?")
    for number, name in enumerate(AGENT_CHOICES, 1):
        print(f"  {number}) {LABELS[name]}")
    try:
        answer = input("Selección múltiple separada por comas (p. ej. 1,2) o 'all': ")
    except EOFError:
        raise InstallError("Sin selección de agentes.") from None
    numbered = {str(number): name for number, name in enumerate(AGENT_CHOICES, 1)}
    return parse_agents(",".join(numbered.get(item.strip(), item) for item in answer.split(",")))


def kind(path):
    try:
        return stat.S_IFMT(path.lstat().st_mode)
    except FileNotFoundError:
        return None


def parents(paths):
    return sorted({parent for path in paths for parent in path.parents if parent != Path(".")},
                  key=lambda path: (len(path.parts), str(path)))


def obstruction(target, path):
    for parent in reversed(path.parents):
        if parent != Path(".") and kind(target / parent) not in (None, stat.S_IFDIR):
            return parent
    return None


def collisions(target, paths):
    alternatives = set()
    if CONFIG in paths:
        alternatives |= {Path("opencode.json"), Path("opencode.jsonc"), Path(".opencode/opencode.json")}
    for path in paths:
        if path.parts[:2] == (".opencode", "agents"):
            alternatives.add(Path(".opencode/agent") / path.name)
        if path.parts[:2] == (".opencode", "skills"):
            for base in (".opencode/skill", ".agents/skills", ".claude/skills"):
                alternatives.add(Path(base) / path.parts[2])
    found = set()
    for path in set(paths) | alternatives:
        obstruction_path = obstruction(target, path)
        if obstruction_path:
            found.add(obstruction_path)
        elif kind(target / path) is not None:
            found.add(path)
    return sorted(found)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_state(target):
    state = target / STATE
    if kind(state) != stat.S_IFDIR or kind(state / "manifest.json") != stat.S_IFREG:
        raise InstallError(f"Estado ajeno o inválido: {state}")
    record = json.loads((state / "manifest.json").read_text())
    if not isinstance(record, dict) or record.get("version") != 1:
        raise InstallError("Formato de estado no compatible.")
    paths = [Path(path) for path in record["files"]]
    directories = record["created_directories"]
    agents = record.get("agents", list(DEFAULT_AGENTS))
    if (not isinstance(agents, list) or not agents or any(agent not in AGENT_CHOICES for agent in agents)
            or not isinstance(record.get("source", ""), str)):
        raise InstallError("Inventario de estado inválido.")
    required = required_paths(agents)
    roots = {ROOT_DIRECTORY[agent] for agent in agents}
    if (not isinstance(record["files"], dict) or not required <= set(paths)
            or any(path not in required and not (ARTIFACT.fullmatch(str(path)) and path.parts[0] in roots)
                   for path in paths)
            or not isinstance(directories, dict)
            or any(not isinstance(identity, list) or len(identity) != 2
                   or not all(isinstance(value, int) for value in identity) for identity in directories.values())
            or not set(directories) <= {str(path) for path in parents(paths)}):
        raise InstallError("Inventario de estado inválido.")
    return record


def extra_state_entries(state, paths):
    files = {Path("manifest.json"), Path("manifest.next")}
    for role in ("backup", "ownership"):
        files.update(Path(role) / path for path in paths)
    directories = set(parents(files))
    extras = []
    for path in state.rglob("*"):
        relative = path.relative_to(state)
        entry_kind = kind(path)
        if (entry_kind == stat.S_IFDIR and relative in directories
                or entry_kind == stat.S_IFREG and relative in files):
            continue
        extras.append(relative)
    return extras


def inspect(target, path, checksum):
    destination = target / path
    if obstruction(target, path):
        return "conflict"
    destination_kind = kind(destination)
    if destination_kind is None:
        return "missing"
    owned = target / STATE / "ownership" / path
    if destination_kind != stat.S_IFREG or kind(owned) != stat.S_IFREG:
        return "conflict"
    actual = destination.lstat()
    original = owned.lstat()
    if ((actual.st_dev, actual.st_ino) != (original.st_dev, original.st_ino)
            or stat.S_IMODE(actual.st_mode) != FILE_MODE
            or digest(destination.read_bytes()) != checksum):
        return "conflict"
    return "intact"


def rollback(target, dry_run, yes):
    state = target / STATE
    if kind(state) is None:
        print("No hay instalación registrada.")
        return 0
    record = read_state(target)
    if record.get("source"):
        print(f"Origen instalado: {record['source']}")
    recorded = [Path(path) for path in record["files"]]
    paths = [*(path for path in CONFIGS if path in recorded), *(path for path in recorded if path not in CONFIGS)]
    for path in paths:
        status = inspect(target, path, record["files"][str(path)])
        if status != "missing":
            print(f"{'Retirar' if status == 'intact' else 'Preservar (conflicto)'}: {path}")
    if not dry_run and not yes:
        return 2
    conflicts = False
    for path in paths:
        status = inspect(target, path, record["files"][str(path)])
        conflicts |= status == "conflict"
        if status == "intact" and not dry_run:
            (target / path).unlink()
    if conflicts:
        print(f"Quedan archivos modificados: conserva {STATE} y resuelve los conflictos antes de repetir.")
        return 1
    extras = extra_state_entries(state, paths)
    for path in paths:
        backup = state / "backup" / path
        if (not obstruction(state, Path("backup") / path) and kind(backup) == stat.S_IFREG
                and digest(backup.read_bytes()) != record["files"][str(path)]):
            extras.append(backup.relative_to(state))
    if extras:
        print("Se preservó el estado con entradas ajenas: " + ", ".join(map(str, sorted(extras))))
        return 1
    if not dry_run:
        for path in reversed(parents(paths)):
            original = record["created_directories"].get(str(path))
            if original and not obstruction(target, path):
                directory = target / path
                if kind(directory) == stat.S_IFDIR:
                    current = directory.lstat()
                    if [current.st_dev, current.st_ino] == original and not any(directory.iterdir()):
                        directory.rmdir()
        shutil.rmtree(state)
    return 0


def write_state(state, record):
    pending = state / "manifest.next"
    pending.write_text(json.dumps(record))
    pending.replace(state / "manifest.json")


def install(target, dry_run, yes, agents=DEFAULT_AGENTS, source=None):
    files = source_files(agents)
    hashes = {str(path): digest(data) for path, data in files.items()}
    state = target / STATE
    if kind(state) is not None:
        record = read_state(target)
        installed = record.get("agents", list(DEFAULT_AGENTS))
        if installed != list(agents):
            raise InstallError(f"Ya hay una instalación para: {', '.join(installed)}. "
                               "Para cambiar la selección de agentes ejecuta antes rollback.")
        if (not record.get("complete") or hashes != record["files"]
                or any(inspect(target, path, hashes[str(path)]) != "intact" for path in files)):
            raise InstallError("Instalación parcial, modificada o de otra versión; revisa rollback --dry-run.")
        print("El perfil ya está instalado e intacto"
              + (f" (origen: {record['source']})." if record.get("source") else "."))
        return 0

    blocked = collisions(target, files)
    if blocked:
        raise InstallError("Colisiones (ningún archivo sobrescrito): " + ", ".join(map(str, blocked)))
    directories = [path for path in parents(files) if kind(target / path) is None]
    print(f"Origen: {source or 'copia local sin versión registrada'}")
    print(f"Destino: {target}")
    print("Agentes: " + ", ".join(LABELS[agent] for agent in agents))
    for path in files:
        print(f"Instalar: {path}")
    print(f"Respaldo e inventario: {STATE}")
    if dry_run or not yes:
        return 0 if dry_run else 2

    record = {"version": 1, "complete": False, "agents": list(agents), "files": hashes,
              "created_directories": {}}
    if source:
        record["source"] = source
    with tempfile.TemporaryDirectory(prefix=f"{STATE}-", dir=target) as staging:
        staged = Path(staging)
        for path, content in files.items():
            for role in ("backup", "ownership"):
                copy = staged / role / path
                copy.parent.mkdir(parents=True, exist_ok=True)
                copy.write_bytes(content)
                copy.chmod(FILE_MODE)
        write_state(staged, record)
        staged.rename(state)
    try:
        for directory in directories:
            destination = target / directory
            destination.mkdir()
            info = destination.lstat()
            record["created_directories"][str(directory)] = [info.st_dev, info.st_ino]
            write_state(state, record)
        for path in files:
            os.link(state / "ownership" / path, target / path, follow_symlinks=False)
        record["complete"] = True
        write_state(state, record)
    except OSError:
        rollback(target, dry_run=False, yes=True)
        raise
    return 0


@contextmanager
def target_lock(target, dry_run):
    descriptor = os.open(target, os.O_DIRECTORY)
    try:
        fcntl.flock(descriptor, (fcntl.LOCK_SH if dry_run else fcntl.LOCK_EX) | fcntl.LOCK_NB)
        yield
    finally:
        os.close(descriptor)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("install", "rollback"))
    parser.add_argument("--target", type=Path, required=True, help="raíz local existente del proyecto")
    parser.add_argument("--agents", help="agentes de código, separados por comas: "
                        + ", ".join(AGENT_CHOICES) + " o all (por defecto: menú interactivo en una terminal; "
                        "opencode si no hay terminal)")
    parser.add_argument("--source", help="origen exacto que se registra en el inventario (versión o commit)")
    confirmation = parser.add_mutually_exclusive_group()
    confirmation.add_argument("--dry-run", action="store_true", help="previsualizar sin escribir")
    confirmation.add_argument("--yes", action="store_true", help="confirmar la operación local")
    args = parser.parse_args()
    try:
        target = args.target.resolve(strict=True)
        if target in {Path.home().resolve(), Path(target.anchor)}:
            raise InstallError("El destino debe ser la raíz de un proyecto local.")
        with target_lock(target, args.dry_run):
            if args.operation == "rollback":
                if args.agents:
                    raise InstallError("rollback retira los agentes registrados en la instalación; no admite --agents.")
                result = rollback(target, args.dry_run, args.yes)
            else:
                if args.agents:
                    agents = parse_agents(args.agents)
                elif sys.stdin.isatty() and sys.stdout.isatty():
                    agents = prompt_agents()
                else:
                    agents = DEFAULT_AGENTS
                result = install(target, args.dry_run, args.yes, agents, args.source)
            if result == 2:
                print("Operación sin aplicar; confirma explícitamente con --yes.", file=sys.stderr)
            return result
    except (OSError, ValueError, KeyError, TypeError, InstallError) as error:
        print(f"desatranquIA: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
