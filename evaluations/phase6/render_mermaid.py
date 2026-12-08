"""Render the specification diagrams with a local Mermaid bundle and Chromium."""

import argparse
import hashlib
import html
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[2]
SOURCES = ("README.md", "WORKFLOWS.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--chromium", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir()
    page = args.output / "diagrams.html"
    diagrams = []
    for name in SOURCES:
        for index, body in enumerate(re.findall(r"^```mermaid\n(.*?)^```", (ROOT / name).read_text(),
                                                re.MULTILINE | re.DOTALL), 1):
            diagrams.append(f'<h2>{name}:{index}</h2><pre class="mermaid">{html.escape(body)}</pre>')
    assert diagrams
    page.write_text(
        '<!doctype html><meta charset="utf-8"><title>desatranquIA Mermaid</title>'
        + "".join(diagrams)
        + f'<script src="{html.escape(args.bundle.resolve(strict=True).as_uri(), quote=True)}"></script>'
        + '<script>mermaid.initialize({startOnLoad: false});'
        + 'mermaid.run().then(() => document.body.dataset.render = "ok")'
        + '.catch(() => document.body.dataset.render = "failed");</script>'
    )
    result = subprocess.run([
        str(args.chromium), "--headless", "--disable-gpu", "--disable-background-networking",
        f"--user-data-dir={args.output.resolve() / 'chromium-profile'}", "--virtual-time-budget=10000",
        "--dump-dom", page.resolve().as_uri(),
    ], check=True, capture_output=True, text=True, timeout=30)
    (args.output / "rendered.html").write_text(result.stdout)
    count = len(re.findall(r'<pre class="mermaid"[^>]*>\s*<svg\b', result.stdout))
    assert 'data-render="ok"' in result.stdout and count == len(diagrams), f"{count}/{len(diagrams)} SVG"
    print(f"{count}/{len(diagrams)} SVG rendered; Mermaid bundle SHA-256 "
          f"{hashlib.sha256(args.bundle.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
