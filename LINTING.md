# Linting Policy

The CI gates that lint the repo, in canonical order.

## Rust

Two gates, both via `./ci.py`, both through `soldr` — never bare
`cargo` (see `ci.toml`'s `[allow] tools` and
[zackees/ci.yml#6](https://github.com/zackees/ci.yml/issues/6)):

| Gate              | Command                                                                |
|-------------------|--------------------------------------------------------------------------|
| `./ci.py fmt`     | `soldr cargo fmt --all -- --check`                                     |
| `./ci.py clippy`  | `soldr cargo clippy --workspace --all-targets --locked -- -D warnings` |

Both run locally today via `./ci.py all`. There is no
`.github/workflows/ci.yml` on this branch right now — see
`docs/ARCHITECTURE.md` — a later round wires these into a workflow
planned by `ci.toml`. Failing format is fixable with `soldr cargo fmt
--all`; failing clippy points at a real issue (a denied warning, an
unused-result, etc.).

## Python (`GATE-020`)

Two gates covering lint, formatting, and static type checking (legacy `pylint`
is retired per `forge-ci/ci.yml#598`):

| Gate                   | Command                                                                                         |
|------------------------|-------------------------------------------------------------------------------------------------|
| `./ci.py ruff`         | `ruff check` (with `I` import-sorting) + `ruff format --check` over Python sources and scripts |
| `./ci.py basedpyright` | `basedpyright` (`[tool.basedpyright]` in `pyproject.toml`) over Python sources and scripts      |

Both tools are provisioned at script-time via `uv run --no-project --with
<tool>==<pin>`, so they never trigger a soldr-backend wheel build to lint
Python files. Combined entry point for `ci-attestations.yml`'s `py-static`
lane: `python3 ci/py_static.py`.

## LOC Budget

| Gate              | Threshold                          |
|-------------------|--------------------------------------|
| `./ci.py loc`     | warn > 1000, fail > 1500 (per file)|

Split convention printed on every failure:
`foo.rs` → `foo/mod.rs` + per-domain submodules, with `pub use`
re-exports in `mod.rs` so the public path is unchanged. The
per-edit half lives in `ci/hooks/loc_guard.py`.

## Agent Maintenance Rule

If you add new tooling:

- write the gate at `ci/gates/<name>.py` with `def run() -> int`,
  using `soldr` for any Rust/wheel command (never bare
  `cargo`/`maturin`)
- register it in `ci.py::GATE_ORDER`
- update [README.md](./README.md) and this file
- explain in the gate's docstring why this gate belongs here instead
  of the language-native default
- once a future round adds `.github/workflows/ci.yml`, also add a step
  there — none exists on this branch yet

## What's intentionally NOT here

- **Legacy Python linters (`pylint`, `mypy`, `flake8`, `black`, `isort`, upstream `pyright`).**
  Banned fleet-wide by `GATE-020`; use `ruff` and `basedpyright` instead.
- **Unified multi-target Rust lint (`soldr lint rust --check --cross-dylint`).**
  Declared in `Cargo.toml` (`[workspace.metadata.soldr]`,
  `[workspace.metadata.soldr.lint]`, `[workspace.metadata.dylint]`) and
  `ci-attestations.yml` (`run: soldr`), and run by both optional `./push`
  (`prooft --push`) and the remote `ci.yml:dylint` job (`RUST-034`).
