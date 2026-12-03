"""Combined GATE-020 Python static lint entry point (`py-static` lane).

Runs `ruff check` (with `I` import-sorting), `ruff format --check`, and
`basedpyright` in sequence. Referenced by `ci-attestations.yml`'s `py-static`
lane (`python/all/basedpyright`, `python/all/ruff-check`,
`python/all/ruff-format`) and by the host `lint` lane in `ci/local_gate.py`.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ci.gates import basedpyright, ruff  # noqa: E402


def main() -> int:
    rc_ruff = ruff.run()
    if rc_ruff != 0:
        return rc_ruff
    return basedpyright.run()


if __name__ == "__main__":
    raise SystemExit(main())
