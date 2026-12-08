#!/bin/sh
# desatranquIA: downloadable installer for the local (per-project) profile.
#
# Recommended use: download, read, then run.
#   curl -fsSLO https://github.com/Oathforge/desatranquIA/releases/download/v0.1.0-rc.2/install.sh
#   less install.sh
#   sh install.sh
#
# It downloads the package of a tagged release (or one explicit commit), checks its checksum and its
# integrity manifest before running anything from it, and delegates every file operation to the
# packaged scripts/install-local.py. It never uses sudo and never installs third-party tools.
set -eu

DESATRANQUIA_VERSION="v0.1.0-rc.2"
REPO_URL="${DESATRANQUIA_REPO_URL:-https://github.com/Oathforge/desatranquIA}"

banner() {
	cat <<'EOF'
    ____                  __                               _______ 
   / __ \___  _________ _/ /__________ _____  ____ ___  __/  _/   |
  / / / / _ \/ ___/ __ `/ __/ ___/ __ `/ __ \/ __ `/ / / // // /| |
 / /_/ /  __(__  ) /_/ / /_/ /  / /_/ / / / / /_/ / /_/ // // ___ |
/_____/\___/____/\__,_/\__/_/   \__,_/_/ /_/\__, /\__,_/___/_/  |_|
                                              /_/                  
EOF
}

usage() {
	banner
	cat <<EOF
Uso: sh install.sh [install|uninstall] [opciones]

Instala el perfil desatranquIA en un proyecto local (o lo retira). Sin --dry-run ni --yes, en una
terminal, abre un asistente: pide el proyecto y los agentes, muestra la previsualización y pide
confirmación. Sin terminal exige --target y --dry-run o --yes.

Origen (por defecto, la versión fijada $DESATRANQUIA_VERSION):
  --version TAG     versión etiquetada (p. ej. v0.1.0-rc.2)
  --channel main    canal de desarrollo: resuelve un único commit de main (requiere git)
  --commit SHA      un commit concreto del repositorio (requiere git)
  --package FILE    paquete local ya descargado; exige FILE.sha256 a su lado

Instalación:
  --target DIR      raíz del proyecto (por defecto, en el asistente, el directorio actual)
  --agents LIST     opencode, claude-code o all (separados por comas)
  --dry-run         previsualizar sin escribir
  --yes             confirmar sin asistente
  -h, --help        mostrar esta ayuda

Repositorio: $REPO_URL (DESATRANQUIA_REPO_URL lo sustituye, p. ej. para un espejo o una prueba).
EOF
}

die() {
	printf 'desatranquIA: %s\n' "$*" >&2
	exit 1
}

operation=install
target=""
version=""
channel=""
commit=""
package=""
agents=""
confirm=""

while [ $# -gt 0 ]; do
	case $1 in
		install | uninstall) operation=$1; shift ;;
		--target | --version | --channel | --commit | --package | --agents)
			[ $# -ge 2 ] || die "falta el valor de $1"
			case $1 in
				--target) target=$2 ;;
				--version) version=$2 ;;
				--channel) channel=$2 ;;
				--commit) commit=$2 ;;
				--package) package=$2 ;;
				--agents) agents=$2 ;;
			esac
			shift 2
			;;
		--dry-run | --yes)
			[ -z "$confirm" ] || die "--dry-run y --yes son excluyentes"
			confirm=$1
			shift
			;;
		-h | --help) usage; exit 0 ;;
		*) die "opción desconocida: $1 (consulta --help)" ;;
	esac
done

sources=0
for value in "$version" "$channel" "$commit" "$package"; do
	[ -z "$value" ] || sources=$((sources + 1))
done
[ "$sources" -le 1 ] || die "elige un solo origen: --version, --channel, --commit o --package"
[ -z "$channel" ] || [ "$channel" = main ] || die "el único canal disponible es main"
[ -z "$commit" ] || printf '%s' "$commit" | grep -Eq '^[0-9a-f]{40}$' || die "--commit exige un SHA-1 completo"
[ -z "$version" ] || printf '%s' "$version" | grep -Eq '^v[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.]+)?$' \
	|| die "versión no válida: $version"
[ "$operation" = install ] || [ -z "$agents" ] || die "uninstall retira los agentes registrados; no admite --agents"
[ "$(id -u)" -ne 0 ] || die "no lo ejecutes como root ni con sudo: instala en un proyecto de tu usuario"

banner

interactive=false
if [ -z "$confirm" ] && [ -t 0 ] && [ -t 1 ]; then
	interactive=true
elif [ -z "$target" ]; then
	die "sin terminal, indica el proyecto con --target DIR y --dry-run o --yes"
fi

command -v python3 >/dev/null 2>&1 || die "se necesita python3 (3.9 o posterior)"
python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 9))' || die "se necesita Python 3.9 o posterior"

work=$(mktemp -d "${TMPDIR:-/tmp}/desatranquia-install.XXXXXX")
trap 'rm -rf "$work"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

fetch() {
	if command -v curl >/dev/null 2>&1; then
		curl -fsSL --proto '=https,file' --retry 2 -o "$2" "$1"
	elif command -v wget >/dev/null 2>&1; then
		wget -q -O "$2" "$1"
	else
		die "se necesita curl o wget para descargar"
	fi
}

# Download (or locate) the package and its checksum; expected_* are checked against VERSION.
expected_version=""
expected_commit=""
if [ -n "$package" ]; then
	[ -f "$package" ] || die "no existe el paquete: $package"
	[ -f "$package.sha256" ] || die "falta la suma de control junto al paquete: $package.sha256"
	archive=$package
	checksum=$package.sha256
elif [ -n "$channel$commit" ]; then
	command -v git >/dev/null 2>&1 || die "el canal main y --commit requieren git"
	if [ -z "$commit" ]; then
		commit=$(git ls-remote "$REPO_URL" refs/heads/main | cut -f1)
		printf '%s' "$commit" | grep -Eq '^[0-9a-f]{40}$' || die "no se pudo resolver main en $REPO_URL"
	fi
	printf 'Descargando el commit %s de %s\n' "$commit" "$REPO_URL"
	git init -q "$work/source"
	git -C "$work/source" fetch -q --depth 1 "$REPO_URL" "$commit" || die "no se pudo descargar el commit $commit"
	git -C "$work/source" -c advice.detachedHead=false checkout -q FETCH_HEAD
	[ "$(git -C "$work/source" rev-parse HEAD)" = "$commit" ] || die "el commit descargado no coincide"
	python3 -I -B "$work/source/scripts/build-package.py" --version main --commit "$commit" \
		--output "$work/dist" >/dev/null || die "no se pudo empaquetar el commit $commit"
	archive=$work/dist/desatranquia-main.tar.gz
	checksum=$archive.sha256
	expected_version=main
	expected_commit=$commit
else
	expected_version=${version:-$DESATRANQUIA_VERSION}
	base="$REPO_URL/releases/download/$expected_version/desatranquia-$expected_version.tar.gz"
	printf 'Descargando desatranquIA %s de %s\n' "$expected_version" "$REPO_URL"
	archive=$work/desatranquia-$expected_version.tar.gz
	checksum=$archive.sha256
	fetch "$base" "$archive" || die "no se pudo descargar $base"
	fetch "$base.sha256" "$checksum" || die "no se pudo descargar $base.sha256"
fi

# Verify checksum, archive layout and manifest before any packaged code runs; extract only then.
mkdir "$work/package"
verified=$(python3 -I - "$archive" "$checksum" "$work/package" "$expected_version" "$expected_commit" <<'PY'
import hashlib, json, re, sys, tarfile
from pathlib import Path, PurePosixPath

archive, checksum, output, version, commit = sys.argv[1:]
def fail(message):
    sys.exit(f"desatranquIA: paquete rechazado: {message}")

data = Path(archive).read_bytes()
fields = Path(checksum).read_text().split()
if len(fields) != 2 or not re.fullmatch(r"[0-9a-f]{64}", fields[0]):
    fail("suma de control ilegible")
if Path(fields[1].lstrip("*")).name != Path(archive).name:
    fail("la suma de control corresponde a otro archivo")
if hashlib.sha256(data).hexdigest() != fields[0]:
    fail("la suma SHA-256 no coincide (descarga corrupta o alterada)")
files = {}
try:
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle.getmembers():
            path = PurePosixPath(member.name)
            if not member.isfile() or path.is_absolute() or ".." in path.parts or len(path.parts) < 2:
                fail(f"entrada no permitida: {member.name}")
            files[path] = bundle.extractfile(member).read()
except (OSError, tarfile.TarError, EOFError) as error:
    fail(f"archivo ilegible ({error})")
roots = {path.parts[0] for path in files}
if len(roots) != 1 or not re.fullmatch(r"desatranquia-[0-9A-Za-z.-]+", next(iter(roots))):
    fail("estructura inesperada")
root = next(iter(roots))
files = {PurePosixPath(*path.parts[1:]).as_posix(): content for path, content in files.items()}
manifest = files.pop("MANIFEST.sha256", None)
if manifest is None:
    fail("falta MANIFEST.sha256")
listed = {}
for line in manifest.decode().splitlines():
    match = re.fullmatch(r"([0-9a-f]{64})  (\S+)", line)
    if not match or match.group(2) in listed:
        fail("manifiesto ilegible")
    listed[match.group(2)] = match.group(1)
if set(listed) != set(files):
    fail("los archivos no coinciden con el manifiesto")
for name, content in files.items():
    if hashlib.sha256(content).hexdigest() != listed[name]:
        fail(f"{name} no coincide con el manifiesto")
for required in ("VERSION", "CONSTITUTION.md", "scripts/install-local.py", "profiles/local-v2/opencode.jsonc"):
    if required not in files:
        fail(f"falta {required}")
info = json.loads(files["VERSION"])
if root != f"desatranquia-{info.get('version')}" or (version and info.get("version") != version):
    fail(f"versión inesperada: {info.get('version')}")
if commit and info.get("commit") != commit:
    fail(f"commit inesperado: {info.get('commit')}")
for name, content in files.items():
    destination = Path(output, name)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)
source = info["version"] if info["version"] != "main" else "main"
if info.get("commit"):
    source += f"@{info['commit']}"
print(f"desatranquIA {source}")
PY
) || exit 1
printf 'Paquete verificado: %s\n' "$verified"

installer() {
	python3 -I -B "$work/package/scripts/install-local.py" "$@"
}

recommend() {
	cat <<'EOF'

Herramientas opcionales recomendadas (no se ha instalado ni activado ninguna):
  - RTK, reduce la salida de los comandos:            https://github.com/rtk-ai/rtk
  - CodeGraph, navega símbolos y dependencias:         https://github.com/colbymchenry/codegraph
  - Context7, documentación según la versión:          https://github.com/upstash/context7
  - Playwright MCP, verifica flujos en el navegador:   https://github.com/microsoft/playwright-mcp
Si una verificación depende del texto exacto de un comando, consérvalo sin filtrar (TEST-07).
EOF
}

ask() {
	printf '%s' "$1" >/dev/tty
	IFS= read -r answer </dev/tty || answer=""
}

if $interactive; then
	if [ -z "$target" ]; then
		ask "Proyecto de destino [$PWD]: "
		target=${answer:-$PWD}
	fi
	if [ "$operation" = install ] && [ -z "$agents" ]; then
		printf '¿Para qué agentes de código?\n  1) OpenCode\n  2) Claude Code\n'
		ask "Selección separada por comas (p. ej. 1,2) o 'all' [1]: "
		agents=""
		for item in $(printf '%s' "${answer:-1}" | tr ',' ' '); do
			case $item in
				1) item=opencode ;;
				2) item=claude-code ;;
			esac
			agents=${agents:+$agents,}$item
		done
	fi
fi

if [ "$operation" = install ]; then
	set -- install --target "$target" --source "$verified"
	[ -z "$agents" ] || set -- "$@" --agents "$agents"
else
	set -- rollback --target "$target"
fi

if $interactive; then
	installer "$@" --dry-run || exit $?
	ask "¿Aplicar estos cambios en $target? [s/N]: "
	case $answer in
		s | S | si | sí | y | yes) ;;
		*) printf 'Sin cambios.\n'; exit 2 ;;
	esac
	confirm=--yes
fi

status=0
installer "$@" ${confirm:+"$confirm"} || status=$?
if [ "$status" -eq 0 ] && [ "$operation" = install ] && [ "$confirm" = --yes ]; then
	recommend
fi
exit "$status"
