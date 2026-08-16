## Context

The project currently has no application code. This change introduces the first executable component: a declarative YAML transformation CLI. See `proposal.md` for the motivation and business context. The requirements are captured in `specs/yaml-transformer-cli/spec.md`.

## Goals / Non-Goals

**Goals:**
- Provide a single, self-contained CLI executable that can be invoked from a shell.
- Load and validate an input YAML file and a rules YAML file.
- Apply a small, extensible set of rule types to transform target YAML values.
- Produce deterministic, well-formed YAML output to stdout or a file.
- Fail fast with clear, actionable error messages for missing files, invalid rules, or unreachable paths.

**Non-Goals:**
- A domain-specific language (DSL) for rules beyond YAML.
- Support for in-place editing of the input file.
- Recursive / glob-based batch processing of multiple files.
- Complex rule chaining, conditionals, or branching logic.
- Web service, library API, or packaging as a published package in this change.

## Decisions

### Use Python 3 with the standard library plus PyYAML
- **Rationale**: Python has first-class YAML support via PyYAML, a robust standard library, and minimal boilerplate for CLI tooling. It is widely available and easy to run on developer machines and CI.
- **Alternatives considered**: Go would produce a single binary but adds more code for YAML manipulation; Node.js would require a `node_modules` footprint. Python offers the best balance of readability and YAML fidelity.

### Use `argparse` for the command-line interface
- **Rationale**: `argparse` is part of the standard library, avoiding an extra dependency for simple positional arguments and optional flags.
- **Alternatives considered**: `click` is more ergonomic for complex subcommands, but the CLI surface is small enough that `argparse` is sufficient.

### Represent rules as a YAML list of objects with a `name`, `target`, and `type`-specific parameters
- **Rationale**: A list of named rules is easy to read, review in version control, and extend with new rule types later. Each rule is self-describing.
- **Alternatives considered**: A compact string-based rule format. Rejected because explicit keys are clearer for non-developer reviewers and simpler to validate.

### Resolve dot-notation targets by traversing nested mappings
- **Rationale**: Dot notation (`metadata.labels.env`) is intuitive for YAML users and maps directly to nested dictionaries. The implementation will split the path on `.` and walk the parsed structure.
- **Alternatives considered**: JSONPath or YAML anchors. Rejected to keep the rule format simple and deterministic.

### Apply rules in the order they appear in the rules file
- **Rationale**: Ordering gives users explicit control over transformations and avoids hidden dependency resolution.
- **Alternatives considered**: Dependency-based execution or alphabetical ordering. Rejected because explicit ordering is predictable and matches user expectations.

### Preserve PyYAML's default round-trip behavior where possible
- **Rationale**: Using `yaml.safe_load` and `yaml.safe_dump` gives predictable parsing and output without executing arbitrary code.
- **Trade-off**: Comments and exact formatting are not guaranteed to round-trip. This is acceptable for data-product migration use cases where the transformed YAML is the artifact of record.

## Risks / Trade-offs

- **[Risk] Comment loss during YAML round-trip** → **Mitigation**: Document that the CLI parses and re-emits YAML; comments may be dropped. Users should treat the output as the new source of truth.
- **[Risk] Rule order creates unintended mutations** → **Mitigation**: Document that rules are applied sequentially and that later rules operate on the results of earlier rules.
- **[Risk] Dot notation cannot target array elements** → **Mitigation**: Scope this change to mapping keys only. Array indexing can be added later as a new rule capability without breaking existing behavior.
- **[Risk] Technology choice may not match future project stack** → **Mitigation**: Keep the design modular so the parser, rule engine, and CLI surface can be reimplemented in another language if the project standardizes elsewhere.

## Migration Plan

Not applicable for this initial component. Future changes can extend the rule schema with new types or add packaging (e.g., `pyproject.toml`, executable script).

## Open Questions

- Should the CLI default to reading `input.yaml` and `rules.yaml` from the working directory, or should both paths be required arguments? The current spec requires explicit paths; this can be revisited during implementation without changing requirements.
- Should `regex_replace` fail when applied to a non-string value, or should it silently skip the rule? The spec targets scalars; implementation can choose strict failure for clarity.
