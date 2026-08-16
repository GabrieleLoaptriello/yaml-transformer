# yaml-transformer-cli Specification

## Purpose

Provides a command-line interface that applies a user-defined rules file to transform an input YAML file in a declarative, repeatable way.

## Requirements

### Requirement: CLI accepts input YAML and rules YAML files
The CLI SHALL accept two file paths: an input YAML file and a rules YAML file, both located in the same directory as the CLI execution context or specified explicitly.

#### Scenario: Both files exist
- **WHEN** the CLI is invoked with a valid input YAML file and a valid rules YAML file
- **THEN** the CLI loads both files without error

#### Scenario: Input file is missing
- **WHEN** the CLI is invoked and the input YAML file does not exist
- **THEN** the CLI exits with a non-zero status and reports that the input file is missing

#### Scenario: Rules file is missing
- **WHEN** the CLI is invoked and the rules YAML file does not exist
- **THEN** the CLI exits with a non-zero status and reports that the rules file is missing

### Requirement: Rules target YAML fields using dot notation
The CLI SHALL interpret each rule's target field as a dot-notation path that identifies a scalar or collection value within the loaded input YAML.

#### Scenario: Top-level field
- **WHEN** a rule targets `name`
- **THEN** the CLI applies the rule to the value at the top-level `name` key

#### Scenario: Nested field
- **WHEN** a rule targets `metadata.labels.env`
- **THEN** the CLI applies the rule to the value at `metadata` → `labels` → `env`

#### Scenario: Missing target path
- **WHEN** a rule targets a path that does not exist in the input YAML
- **THEN** the CLI reports the unreachable path and exits with a non-zero status

### Requirement: Direct substitution rule
The CLI SHALL support a `substitute` rule type that replaces the value at the target path with a configured literal value.

#### Scenario: Replace scalar value
- **WHEN** a `substitute` rule targets `status` with the value `migrated`
- **THEN** the output YAML contains `status: migrated`

### Requirement: Regex replacement rule
The CLI SHALL support a `regex_replace` rule type that matches a pattern against the string value at the target path and replaces matching substrings with a configured replacement string.

#### Scenario: Replace substring
- **WHEN** a `regex_replace` rule targets `description` with pattern `old-service` and replacement `new-service`
- **THEN** every occurrence of `old-service` in `description` is replaced with `new-service`

#### Scenario: Regex does not match
- **WHEN** a `regex_replace` rule is applied to a value that does not contain the pattern
- **THEN** the value remains unchanged

### Requirement: Mapping rule
The CLI SHALL support a `map` rule type that replaces the value at the target path by looking it up in a configured key-value table, leaving unmatched values unchanged.

#### Scenario: Value exists in mapping
- **WHEN** a `map` rule targets `tier` with mapping `free → basic` and `premium → enterprise`
- **THEN** the value `free` is replaced with `basic`

#### Scenario: Value not in mapping
- **WHEN** a `map` rule targets `tier` and the current value is not present in the mapping
- **THEN** the current value remains unchanged

### Requirement: CLI emits transformed YAML
The CLI SHALL output the transformed YAML, preserving original structure and formatting where practical.

#### Scenario: Default stdout output
- **WHEN** the CLI completes all rules successfully
- **THEN** the transformed YAML is written to stdout

#### Scenario: Output to file
- **WHEN** the CLI is invoked with an optional output file path
- **THEN** the transformed YAML is written to the specified file instead of stdout

### Requirement: Rules file validation
The CLI SHALL validate that every rule defines a `name`, a `target` path, and a supported `type` with the parameters required by that type.

#### Scenario: Rule missing required fields
- **WHEN** a rule lacks `name`, `target`, or `type`
- **THEN** the CLI reports the invalid rule and exits with a non-zero status

#### Scenario: Unsupported rule type
- **WHEN** a rule uses a type other than `substitute`, `regex_replace`, or `map`
- **THEN** the CLI reports the unsupported type and exits with a non-zero status
