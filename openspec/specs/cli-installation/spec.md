# cli-installation Specification

## Purpose

Defines how the YAML transformer CLI is packaged and installed so that it can be
run as a plain console command (`yaml-transformer`) without invoking the Python
interpreter explicitly.

## Requirements

### Requirement: Package installs with pip
The repository SHALL provide standard Python packaging metadata so that
`pip install <repo-path>` (or `pipx install <repo-path>`) installs the
`yaml_transformer` package together with its PyYAML dependency.

#### Scenario: Install from repository
- **WHEN** a user runs `pip install .` from the repository root on Python 3.10+
- **THEN** the `yaml_transformer` package and PyYAML are installed successfully

#### Scenario: Dependency resolution
- **WHEN** the package is installed into an environment without PyYAML
- **THEN** the installer resolves and installs PyYAML automatically

### Requirement: Console command runs the CLI
After installation, the system SHALL provide a `yaml-transformer` console
command that runs the CLI with the same arguments, behavior, output, and exit
codes as `python -m yaml_transformer`.

#### Scenario: Run installed command
- **WHEN** a user runs `yaml-transformer <input.yaml> <rules.yaml>` after installation
- **THEN** the transformed YAML is written to stdout exactly as with
  `python -m yaml_transformer`

#### Scenario: Error handling matches module invocation
- **WHEN** the installed `yaml-transformer` command is invoked with a missing
  input file or an invalid rules file
- **THEN** it exits non-zero with the same error message as
  `python -m yaml_transformer`

#### Scenario: Output file option
- **WHEN** the installed command is invoked with `--output <output.yaml>`
- **THEN** the transformed YAML is written to the specified file

### Requirement: Module invocation remains supported
Installing the package SHALL NOT break the existing `python -m yaml_transformer`
invocation; both invocation styles MUST coexist.

#### Scenario: Module invocation after installation
- **WHEN** the package is installed and a user runs `python -m yaml_transformer
  <input.yaml> <rules.yaml>`
- **THEN** the CLI behaves exactly as before installation

### Requirement: Installation instructions documented
The project documentation SHALL document how to install the CLI (including
isolated installation via pipx) and how to invoke the `yaml-transformer`
command.

#### Scenario: README documents the console command
- **WHEN** a user reads the README installation and usage sections
- **THEN** both `pip install .` / `pipx install .` and the
  `yaml-transformer <input.yaml> <rules.yaml>` invocation are described
