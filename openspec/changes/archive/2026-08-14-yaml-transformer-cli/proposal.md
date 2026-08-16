## Why

The project needs a repeatable, declarative way to transform YAML data products during migrations. Currently, ad-hoc scripts or manual edits are required to reshape input YAML files, which is error-prone and hard to review. A CLI tool that reads a YAML input and a separate rules file will let users define transformations as data, enabling version-controlled, auditable, and reusable migrations.

## What Changes

- Add a new command-line tool that loads an input YAML file and a rules file from the same directory.
- Support rule types that can transform target YAML fields using dot-notation paths, including:
  - Direct substitution (replace a scalar value)
  - Regex replacement (match and replace within a scalar value)
  - Mapping / lookup (replace a value by looking it up in a table)
- Validate that required files exist and that rules reference reachable YAML paths.
- Emit the transformed YAML to stdout or an optional output file.

## Suggested Future Transformations

The initial rule set is intentionally small. The following rule types are suggested for future iterations once the core engine is stable:

- `delete`: Remove a field from the input YAML.
- `rename`: Move the value from one dot-notation path to another.
- `append`: Add an element to a list at the target path.
- `cast`: Convert a scalar value to another type (e.g., string to integer or boolean).
- `conditional`: Apply a nested rule only when the current value matches a predicate.

## Capabilities

### New Capabilities

- `yaml-transformer-cli`: Declarative YAML transformation CLI driven by an external rules file.

### Modified Capabilities

- None.

## Impact

- New CLI entry point / executable added to the project.
- New file formats for input YAML and rules YAML.
- No breaking changes to existing code or APIs.
