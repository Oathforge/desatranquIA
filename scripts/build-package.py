"""Build the distributable desatranquIA package: only the installation files and their integrity manifest.

Output, in --output:
  desatranquia-<version>.tar.gz         reproducible archive with a single top-level directory
  desatranquia-<version>.tar.gz.sha256  checksum of the archive (sha256sum format)
  install.sh                            the downloadable installer, pinned to the same version
"""

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile


ROOT = Path(__file__).resolve().parents[1]
PATTERNS = (
    "CONSTITUTION.md",
    "LICENSE",
    "scripts/install-local.py",
    "profiles/local-v2/opencode.jsonc",
    "profiles/local-v2/agents/desatranquia-*.md",
    "profiles/local-v2/skills/desatranquia-*/SKILL.md",
)
VERSION = re.compile(r"v\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?|main")
COMMIT = re.compile(r"[0-9a-f]{40}")
PINNED = re.compile(r'^DESATRANQUIA_VERSION="([^"]*)"$', re.M)


class BuildError(Exception):
    pass


def package_files(root):
    files = {}
    for pattern in PATTERNS:
        matches = sorted(path for path in root.glob(pattern) if path.is_file() and not path.is_symlink())
        if not matches:
            raise BuildError(f"Falta en el origen: {pattern}")
        for path in matches:
            files[path.relative_to(root).as_posix()] = path.read_bytes()
    return files


def git_commit(root):
    try:
        commit = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True,
                                text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", *PATTERNS],
                               capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return None if dirty or not COMMIT.fullmatch(commit) else commit


def add(archive, name, data, mode=0o644):
    info = tarfile.TarInfo(name)
    info.size, info.mode, info.mtime = len(data), mode, 0
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    archive.addfile(info, io.BytesIO(data))


def build(root, version, commit, output):
    if not VERSION.fullmatch(version):
        raise BuildError(f"Versión no válida: {version} (usa vX.Y.Z[-pre] o main).")
    if commit is not None and not COMMIT.fullmatch(commit):
        raise BuildError("El commit debe ser un SHA-1 completo en minúsculas.")
    if version == "main" and commit is None:
        raise BuildError("El canal main exige el commit exacto.")
    installer = (root / "install.sh").read_bytes()
    pinned = PINNED.search(installer.decode())
    if version != "main" and (not pinned or pinned.group(1) != version):
        raise BuildError(f"install.sh fija {pinned and pinned.group(1)!r}; actualízalo a {version!r}.")
    files = package_files(root)
    files["VERSION"] = (json.dumps({"version": version, "commit": commit}, sort_keys=True) + "\n").encode()
    manifest = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items()))
    name = f"desatranquia-{version}"
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
            for path, data in sorted(files.items()):
                add(archive, f"{name}/{path}", data)
            add(archive, f"{name}/MANIFEST.sha256", manifest.encode())
    output.mkdir(parents=True, exist_ok=True)
    package = output / f"{name}.tar.gz"
    package.write_bytes(buffer.getvalue())
    (output / f"{package.name}.sha256").write_text(f"{hashlib.sha256(buffer.getvalue()).hexdigest()}  {package.name}\n")
    shutil.copyfile(root / "install.sh", output / "install.sh")
    return package


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", required=True, help="etiqueta de la versión (vX.Y.Z[-pre]) o main")
    parser.add_argument("--commit", help="commit exacto del origen (por defecto, HEAD si el árbol está limpio)")
    parser.add_argument("--output", type=Path, required=True, help="directorio de salida")
    parser.add_argument("--source", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        commit = args.commit or git_commit(args.source)
        package = build(args.source.resolve(), args.version, commit, args.output)
    except (OSError, BuildError) as error:
        print(f"desatranquIA: {error}", file=sys.stderr)
        return 1
    print(package)
    return 0


if __name__ == "__main__":
    sys.exit(main())
