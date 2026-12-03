#!/usr/bin/env python3
"""Parse every ```mermaid block of a PR body with mermaid-cli.

Exit 0: every block parses. Exit 1: a block does not parse (its number and the error are printed).
Exit 2: mermaid-cli cannot run here (no npx, no network, no browser), so nothing was checked.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BLOCK = re.compile(r"^```mermaid[ \t]*\n(.*?)^```[ \t]*$", re.S | re.M)
TRACE = re.compile(r"\s*(at |Parser\.)")
PROBE = "flowchart LR\n  a --> b\n"


def blocks(body):
    return BLOCK.findall(body)


def render(source):
    """Return None when mermaid-cli renders the diagram, else its error output."""
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp, "d.mmd")
        src.write_text(source)
        try:
            # ponytail: latest mermaid-cli, not GitHub's exact Mermaid version; pin it if the two disagree.
            run = subprocess.run(
                ["npx", "-y", "@mermaid-js/mermaid-cli", "-q", "-i", str(src), "-o", str(Path(tmp, "d.svg"))],
                capture_output=True, text=True, timeout=300,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            return str(error)
        if run.returncode == 0:
            return None
        lines = (run.stderr + run.stdout).strip().splitlines()
        return "\n".join(line for line in lines if not TRACE.match(line))


def check(body, render=render):
    found = blocks(body)
    if not found:
        return 0, []
    if render(PROBE) is not None:
        return 2, ["mermaid-cli cannot run here: diagrams not parse-checked"]
    errors = [f"block {n}: {error}" for n, source in enumerate(found, 1) if (error := render(source)) is not None]
    return (1 if errors else 0), errors


if __name__ == "__main__":
    code, lines = check(Path(sys.argv[1]).read_text())
    print("\n".join(lines) if lines else "ok")
    sys.exit(code)
