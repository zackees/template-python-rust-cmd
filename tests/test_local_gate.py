"""Attestation and lane-shape contract for `ci-attestations.yml`, `./push`, and `ci/local_gate.py`.

Lint never runs under Bosn (`GATE-016`): the host `lint` lane runs `ci/py_static.py`
and `soldr lint rust --check --cross-dylint`, standalone `ci-attestations.yml`
maps only `ci.yml:dylint` (never product tests, `GATE-019`), and `./push`
delegates to `prooft --push` (`GATE-014`).
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

local_gate = importlib.import_module("ci.local_gate")
act_orchestrate = importlib.import_module("ci.localrun.act_orchestrate")


def test_standalone_ci_attestations_has_no_local_gate_toml() -> None:
    assert not (REPO_ROOT / "local-gate.toml").exists()
    assert (REPO_ROOT / "ci-attestations.yml").is_file()


def test_ci_attestations_declares_soldr_and_gate_020_python_lint_only() -> None:
    body = "\n".join(
        line
        for line in (REPO_ROOT / "ci-attestations.yml")
        .read_text(encoding="utf-8")
        .splitlines()
        if not line.lstrip().startswith("#")
    )
    for expected in (
        "run: soldr",
        "stage: lint",
        "rust/all/lint: {lane: rust}",
        "python/all/basedpyright: {lane: py-static}",
        "python/all/ruff-check: {lane: py-static}",
        "python/all/ruff-format: {lane: py-static}",
        "ci.yml:dylint:",
    ):
        assert expected in body, expected
    assert "ci.yml:fast" not in body
    assert "stage: test" not in body


def test_push_delegates_to_prooft_with_remote_build() -> None:
    push = (REPO_ROOT / "push").read_text(encoding="utf-8")
    assert "prooft" in push
    assert "--push" in push
    assert "SOLDR_REMOTE_BUILD" in push


def test_lint_lane_runs_py_static_and_soldr_lint_on_host() -> None:
    assert local_gate.lane_commands("lint") == [
        ["python3", "ci/py_static.py"],
        ["soldr", "lint", "rust", "--check", "--cross-dylint"],
    ]


@pytest.mark.parametrize("lane", local_gate.BOSN_LANES)
def test_bosn_lanes_never_select_a_lint_job(lane: str) -> None:
    (command,) = local_gate.lane_commands(lane)
    assert command[:3] == ["bosn", "ci", "run"]
    job = command[command.index("--job") + 1]
    assert job == lane
    assert job not in act_orchestrate.LINT_JOBS


def test_act_refuses_lint_jobs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    passed = SimpleNamespace(exit_code=0)
    monkeypatch.setattr(act_orchestrate, "run_precheck", lambda *_a, **_k: passed)
    assert act_orchestrate.run_act(tmp_path, lanes_arg="dylint", title="") == 1
    assert act_orchestrate.run_act(tmp_path, lanes_arg=None, title="[ci-full] x") == 1


# `run:` fragments of every lint step; each must live in the `dylint` job
# (attested by `ci-attestations.yml`), never in the `fast` job.
LINT_RUN_FRAGMENTS = (
    "ruff check",
    "ruff format --check",
    "basedpyright",
    "soldr lint rust --check --cross-dylint",
)


def _run_lines(workflow: str, job: str, next_job: str) -> list[str]:
    start = workflow.index(f"\n  {job}:\n")
    end = workflow.index(f"\n  {next_job}:\n", start)
    return [line for line in workflow[start:end].splitlines() if "run:" in line]


def test_lint_steps_live_in_dylint_job_not_fast() -> None:
    workflow = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(
        encoding="utf-8"
    )
    fast = _run_lines(workflow, "fast", "dylint")
    dylint = _run_lines(workflow, "dylint", "platform-build")
    for fragment in LINT_RUN_FRAGMENTS:
        assert not any(fragment in line for line in fast), fragment
        assert any(fragment in line for line in dylint), fragment
    assert "-m pylint" not in workflow
