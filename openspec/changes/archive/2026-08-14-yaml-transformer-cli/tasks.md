## 1. Project Setup

- [x] 1.1 Create the Python package directory and CLI entry-point module.
- [x] 1.2 Add a dependency manifest (e.g., `requirements.txt` or `pyproject.toml`) declaring PyYAML.
- [x] 1.3 Add a `.gitignore` for Python artifacts.

## 2. File Loading and Validation

- [x] 2.1 Implement input YAML loader that checks file existence and reports a clear error on missing files.
- [x] 2.2 Implement rules YAML loader that checks file existence and reports a clear error on missing files.
- [x] 2.3 Implement rule schema validation: every rule MUST have `name`, `target`, and `type`; report invalid rules and exit non-zero.
- [x] 2.4 Reject unsupported rule types with a clear error message.

## 3. Path Resolution

- [x] 3.1 Implement dot-notation path resolver that walks nested mappings.
- [x] 3.2 Report unreachable target paths and exit non-zero when a rule references a path that does not exist.

## 4. Rule Engine

- [x] 4.1 Implement `substitute` rule that replaces the value at the target path with a literal value.
- [x] 4.2 Implement `regex_replace` rule that replaces matching substrings in a scalar string value.
- [x] 4.3 Implement `map` rule that replaces a value by looking it up in a configured key-value table.
- [x] 4.4 Apply rules sequentially in the order they appear in the rules file.

## 5. CLI and Output

- [x] 5.1 Implement `argparse` CLI accepting input YAML path, rules YAML path, and optional output file path.
- [x] 5.2 Write transformed YAML to stdout by default.
- [x] 5.3 Write transformed YAML to the specified output file when `--output` is provided.

## 6. Tests and Documentation

- [x] 6.1 Add unit tests for path resolution and each rule type.
- [x] 6.2 Add integration tests invoking the CLI with sample input and rules files.
- [x] 6.3 Add a README section documenting installation, rule file format, and example usage.
