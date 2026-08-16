# AGENTS.md

Guidance for AI coding agents working in this repository.

## Project Overview

**Data Product Migration Tool — YAML Transformer**: a Python 3.10+ CLI that
applies a declarative rules file to transform an input YAML file in a
repeatable, auditable way. Transformations live in version control as data,
not ad-hoc scripts.

- Single runtime dependency: PyYAML (`requirements.txt`)
- No build step; the package is run directly via `python -m yaml_transformer`

## Commands

```bash
# Install dependencies (working from a checkout)
pip install -r requirements.txt

# Or install the CLI as a `yaml-transformer` command on PATH
pip install .

# Run the tool
yaml-transformer <input.yaml> <rules.yaml> [--output <output.yaml>]
# Equivalent module invocation
python -m yaml_transformer <input.yaml> <rules.yaml> [--output <output.yaml>]

# Run the full test suite (pytest)
python -m pytest tests/
```

There is no linter/formatter configuration; keep style consistent with the
existing code (PEP 8, docstrings at module and function level).

## Project Layout

```
yaml_transformer/   # CLI package
├── __main__.py     # Entry point (python -m yaml_transformer)
├── cli.py          # argparse CLI, output/emission
├── loader.py       # Loading + validation of input and rules YAML
├── paths.py        # Target path grammar: tokenize, resolve, write
├── rules.py        # Rule engine (sequential application)
└── errors.py       # Shared error hierarchy (TransformerError base)
tests/              # pytest unit/integration tests, mirroring modules
openspec/           # OpenSpec change management (archived changes, specs)
```

## Architecture Notes

- **Error handling**: all user-facing failures derive from
  `TransformerError` (`FileLoadError`, `RuleValidationError`,
  `PathSyntaxError`, `PathResolutionError`). Raise these rather than generic
  exceptions; the CLI catches them and exits non-zero with a clear message.
- **Fail-fast validation**: rules are validated up front in `loader.py`
  (required fields `name`/`target`/`type`, supported types
  `substitute`/`regex_replace`/`map`, type-specific params, boolean
  `if_exists`).
- **Path grammar** (`paths.py`): `key`, `key[n]` (negative indices allowed),
  `key[*]` wildcard; segments compose at any depth. Wildcard match sets are
  computed once per rule before rewriting, so rules only rewrite existing
  values.
- **Strictness contract**: missing keys are hard errors unless a rule sets
  `if_exists: true`; `if_exists` never suppresses type mismatches (wrong
  shape is always an error). Preserve this contract when modifying behavior.
- **Error messages** must name the rule, the failing segment, and the concrete
  matched path (wildcards substituted with actual indices) plus available keys.
- **Sequential semantics**: rules apply in file order; later rules see earlier
  rules' output. Preserve this in any engine change.
- Output re-emits YAML; comments and original formatting are not preserved by
  design.

## Testing Conventions

- Tests live in `tests/` and mirror module names
  (`test_cli.py`, `test_loader.py`, `test_paths.py`, `test_rules.py`).
- Cover both success paths and error paths (fail-fast validation is a core
  feature — assert specific error types and messages).
- Run `python -m pytest tests/` after any change; all tests must pass.

## OpenSpec Workflow

This repo uses OpenSpec (`openspec/`) for change management. Completed changes
are archived under `openspec/changes/archive/`; current specs live under
`openspec/specs/`. When asked to propose, implement, or archive a change, use
the corresponding skill in `.pi/skills/` (e.g. `openspec-propose`,
`openspec-apply-change`, `openspec-archive-change`) and follow the OpenSpec
conventions in `openspec/config.yaml`.
