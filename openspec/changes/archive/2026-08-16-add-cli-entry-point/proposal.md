# Proposal: add-cli-entry-point

## Why

The tool is currently only runnable via `python -m yaml_transformer`, which requires
cloning the repo, remembering the module path, and having the interpreter and
dependencies on hand. An installable console script (`yaml-transformer`) makes the
CLI ergonomic to install once (`pip install .` or `pipx install .`) and run
everywhere, which matters for a migration tool intended to be used repeatably
across machines and pipelines.

## What Changes

- Add standard Python packaging metadata (`pyproject.toml`) for the
  `yaml_transformer` package, declaring the PyYAML dependency and Python 3.10+.
- Declare a console script entry point `yaml-transformer` that invokes the
  existing `cli.main` function, so after installation the CLI runs as
  `yaml-transformer <input.yaml> <rules.yaml> [--output <output.yaml>]`.
- Keep `python -m yaml_transformer` working unchanged (no **BREAKING** changes).
- Update README installation/usage sections to document `pip install .` /
  `pipx install .` and the `yaml-transformer` command.

## Capabilities

### New Capabilities

- `cli-installation`: The package can be installed with pip/pipx from the
  repository, producing a `yaml-transformer` console command that behaves
  identically to `python -m yaml_transformer`.

### Modified Capabilities

_(none — the `yaml-transformer-cli` capability's requirements are unchanged;
the entry point reuses the same `main()` code path.)_

## Impact

- **New file**: `pyproject.toml` (project metadata, `console_scripts` entry
  point, dependency on PyYAML).
- **Code**: no behavioral change; the console script calls the existing
  `yaml_transformer.cli:main`.
- **Docs**: README installation/usage; AGENTS.md commands section if needed.
- **Dependencies**: PyYAML remains the single runtime dependency (declared in
  `pyproject.toml`; `requirements.txt` stays for direct environment setup).
- **Tests**: new tests asserting the console script is installed and functional
  (invoking the installed `yaml-transformer` executable in an installed
  environment), plus existing suite must keep passing.
