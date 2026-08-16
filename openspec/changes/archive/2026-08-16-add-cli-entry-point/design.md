# Design: add-cli-entry-point

## Context

The `yaml_transformer` package is run via `python -m yaml_transformer` and has
no packaging metadata: `requirements.txt` is the only dependency declaration.
The CLI entry logic already lives in a single function,
`yaml_transformer/cli.py::main()`, invoked by `__main__.py`. Adding packaging
metadata and a console script reuses that function; no new runtime behavior is
introduced (see proposal.md — Why).

## Goals / Non-Goals

**Goals:**

- `pip install .` and `pipx install .` from the repo root both work on
  Python 3.10+ and produce a `yaml-transformer` executable on `PATH`.
- One source of truth for the console entry point, so `python -m
  yaml_transformer` and `yaml-transformer` cannot drift apart.
- Keep PyYAML as the only runtime dependency.

**Non-Goals:**

- Publishing to PyPI (can be a later, independent change).
- Adding build-time dependencies beyond the standard setuptools backend.
- Versioning automation (version stays as the literal in
  `yaml_transformer/__init__.py`).

## Decisions

### 1. Use `pyproject.toml` with the setuptools backend

Standard PEP 621 metadata in a new `pyproject.toml`: `[project]` table with
`name = "yaml-transformer"`, `requires-python = ">=3.10"`,
`dependencies = ["PyYAML>=6.0"]`, and
`[project.scripts] yaml-transformer = "yaml_transformer.cli:main"`.

- *Why setuptools*: already present in every environment, no new dev
  dependencies, works with `pip install .`, `pipx install .`, and `pip wheel`.
- *Alternatives*: Poetry/PDM/uv backends would add lockfile/build tooling the
  project doesn't otherwise need; a legacy `setup.py` is deprecated for new
  projects.

### 2. Point the console script at `cli:main`, not `__main__`

The script target is `yaml_transformer.cli:main` (the function `__main__.py`
already wraps). Console scripts must reference a callable; `__main__` is a
module-guard pattern, not a callable entry.

- *Why this keeps behavior identical*: both invocation styles share the exact
  same `main()` returning the process exit code.

### 3. Keep `requirements.txt` alongside `pyproject.toml`

- *Why*: the AGENTS.md/README workflow uses `pip install -r requirements.txt`
  for working directly from a checkout; keeping both is standard practice and
  avoids touching contributor workflow. `pyproject.toml` is authoritative for
  installs.

### 4. Version sourced from `__init__.py`

`pyproject.toml` uses `dynamic = ["version"]` with
`[tool.setuptools.dynamic] version = {attr = "yaml_transformer.__version__"}`,
so the single existing `__version__` literal stays authoritative.

- *Alternative rejected*: duplicating the version string in `pyproject.toml`
  invites drift.

## Risks / Trade-offs

- [Console script not on `PATH` in odd shells] → Document `pipx` / `--user`
  installs in the README; the module invocation remains as fallback.
- [Tests for the installed script need an install step] → Test via
  `pip install .` into a venv (or `pip install --target` temp dir) in the test
  setup, invoking the script with the venv's Python on `PATH`; keep such
  integration tests few and cheap.
- [setuptools auto-discovery picks up `tests/`] → Explicitly configure
  `[tool.setuptools] packages = ["yaml_transformer"]` so `tests` and
  `openspec/` are never packaged.

## Migration Plan

1. Add `pyproject.toml`; verify `pip install .` into a fresh venv and that
   `yaml-transformer`, `python -m yaml_transformer`, and the existing test
   suite all work.
2. Update README (and AGENTS.md commands) to document installation and the
   console command.
3. Rollback: delete `pyproject.toml` and revert docs; nothing else changes.

## Open Questions

None.
