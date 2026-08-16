# Proposal: add-array-targeting

## Why

The tool currently resolves dot-notation targets through nested mappings only. Data product YAMLs routinely contain arrays of scalars (tag lists) and arrays of objects (containers, endpoints, dependencies), and today no rule can target them: there is no way to rewrite one field inside every element of a list, apply a transform element-wise, or pin a rule to a specific element. Real migrations hit this wall immediately.

## What Changes

- Extend the target path grammar with array indexing: `key[n]` may appear after any key segment, including negative indices (`[-1]` = last element).
- Extend the target path grammar with the wildcard `[*]`: matches every element of the array, with any number of wildcards per path (nested fan-out, e.g. `a[*].b[*].c`).
- Wildcard fan-out applies the rule's existing transform (`substitute`, `regex_replace`, `map`) to each matched element. **No new rule types are introduced.**
- Add an optional per-rule boolean field `if_exists` (default `false`). When `true`, branches where a key is missing are skipped instead of raising an error.
- Missing keys remain a hard error by default (strict). Type mismatches (non-list where a list was promised, non-mapping where a key walk was promised, non-string for `regex_replace`) are **always** hard errors, regardless of `if_exists`.
- Error messages for path failures report the concrete matched path with actual indices (e.g. `a[3].b[1]`), not the abstract wildcard path.
- Path segments containing `[` in key position are rejected at validation (reserved for indexing syntax). `containers.[0]` style bracket-after-dot forms are also rejected.

## Capabilities

### New Capabilities
- `array-targeting`: path grammar for array indexing (`key[n]`, negative indices) and wildcards (`[*]`, nested), wildcard fan-out semantics, `if_exists` per-rule leniency, strict-by-default and type-mismatch error behavior, and concrete-path error reporting.

### Modified Capabilities
<!-- No existing specs are present in openspec/specs/; array-targeting is introduced as a new capability. -->

## Impact

- **Code**: `yaml_transformer/paths.py` (rewrite: tokenizer + multi-match resolution + location-aware write-back), `yaml_transformer/rules.py` (fan-out loop, `if_exists` handling), `yaml_transformer/errors.py` (richer path error messages), `yaml_transformer/cli.py` (no expected CLI surface changes beyond rule validation of new fields).
- **Compatibility**: existing rules files with mapping-only dot-notation targets behave identically. New syntax is additive; no breaking changes.
- **Docs**: README path-grammar section, rule format table (`if_exists` field), behavior notes on strictness.
- **Dependencies**: none (PyYAML only, unchanged).
- **Out of scope**: conditionals (`when` guards), `each` rule with nested sub-rules, slices (`[0:2]`), addition/deletion of fields.
