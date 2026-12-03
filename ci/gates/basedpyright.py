"""Python static type checking via basedpyright (GATE-020 / GEN-004).

Replaces retired pylint per forge-ci/ci.yml#598 / #607 (`GATE-020`).
Configuration lives in root `pyproject.toml`'s `[tool.basedpyright]` table.

Invoked via `uv run --no-project --with basedpyright==<pin>`, same reasoning as
`ci/gates/ruff.py`: avoid triggering the soldr PEP 517 wheel build a bare
`uv run` would demand from the root `pyproject.toml`. Unlike retired pylint,
basedpyright reads `src/template_python_rust_cmd/_native.pyi` directly and does
not require compiling the Rust `_native` extension first.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGETS = ["src", "tests", "ci", "action", "ci.py", "lint", "test", "install", "push"]

# Bump deliberately when adopting a newer basedpyright -- same determinism
# rationale as ruff.py's RUFF_PIN. `pytest` and `pyyaml` are included in the
# ephemeral env so basedpyright can resolve imports in `tests/` and `ci/gates/`.
BASEDPYRIGHT_PIN = "basedpyright==1.40.2"


def run() -> int:
    if shutil.which("uv") is None:
        print("uv not on PATH; cannot run basedpyright gate", file=sys.stderr)
        return 1
    cmd = [
        "uv",
        "run",
        "--no-project",
        "--with",
        BASEDPYRIGHT_PIN,
        "--with",
        "pytest",
        "--with",
        "pyyaml",
        "basedpyright",
        *TARGETS,
    ]
    print(f"+ {' '.join(cmd)}", flush=True)
    env = {
        k: v
        for k, v in os.environ.items()
        if k != "VIRTUAL_ENV" and not k.startswith("UV_")
    }
    proc = subprocess.run(cmd, cwd=ROOT, env=env, check=False)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(run())
