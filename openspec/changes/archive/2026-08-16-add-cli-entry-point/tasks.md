# Tasks: add-cli-entry-point

## 1. Packaging metadata

- [x] 1.1 Create `pyproject.toml` with PEP 621 metadata: name `yaml-transformer`,
      `requires-python = ">=3.10"`, `dependencies = ["PyYAML>=6.0"]`, dynamic
      version from `yaml_transformer.__version__`, explicit
      `[tool.setuptools] packages = ["yaml_transformer"]`
- [x] 1.2 Add `[project.scripts]` entry point
      `yaml-transformer = "yaml_transformer.cli:main"`

## 2. Verification

- [x] 2.1 Verify `pip install .` in a fresh venv installs the package, resolves
      PyYAML, and puts `yaml-transformer` on `PATH`
- [x] 2.2 Verify the installed `yaml-transformer <input.yaml> <rules.yaml>`
      produces identical stdout, exit codes, and error messages as
      `python -m yaml_transformer` (including `--output`)
- [x] 2.3 Verify `python -m yaml_transformer` still works after installation

## 3. Tests

- [x] 3.1 Add an integration test that builds/installs the package into a
      temporary venv (or `pip install --target` dir) and invokes the installed
      `yaml-transformer` executable against a known input/rules pair,
      asserting success output and a non-zero exit for a missing input file
- [x] 3.2 Run the full suite `python -m pytest tests/` — all tests pass

## 4. Documentation

- [x] 4.1 Update README: installation via `pip install .` / `pipx install .`
      and the `yaml-transformer` usage examples alongside the existing
      `python -m` form
- [x] 4.2 Update AGENTS.md commands section with the install command and
      console-script invocation
