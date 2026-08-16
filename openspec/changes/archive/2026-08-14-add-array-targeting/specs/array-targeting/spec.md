# Spec Delta: array-targeting

## Purpose

Extends rule targeting so rules can index into arrays (`key[n]`), fan out over every array element (`key[*]`, nested), and opt into lenient handling of missing keys via a per-rule `if_exists` flag, while keeping the existing mapping-only dot-notation behavior unchanged.

## ADDED Requirements

### Requirement: Array index targeting

A rule target path SHALL support array indexing with `key[n]`, where the bracket may follow any key segment and further segments MAY continue after it (e.g. `spec.containers[0].image`). Negative indices SHALL be supported with Python semantics (`[-1]` is the last element).

#### Scenario: Index into an array and continue walking
- **WHEN** a rule targets `containers[0].image` and the input has at least one container with an `image` key
- **THEN** the transform is applied to the `image` value of the first element only

#### Scenario: Negative index
- **WHEN** a rule targets `items[-1].name` on an array with 3 elements
- **THEN** the transform is applied to the `name` value of the third element

#### Scenario: Index out of range fails
- **WHEN** a rule targets `containers[5]` on a 2-element array
- **THEN** the tool exits non-zero with an error naming the rule and the concrete failing path

#### Scenario: Index on a non-array fails
- **WHEN** a rule targets `metadata[0]` and `metadata` is a mapping
- **THEN** the tool exits non-zero with a type-mismatch error, even if `if_exists` is `true`

### Requirement: Wildcard fan-out over array elements

A rule target path SHALL support the wildcard `key[*]`, which matches every element of the array. A single path MAY contain any number of wildcards (e.g. `a[*].b[*].c`), producing the cartesian set of concrete locations in document order, depth-first. The rule's transform SHALL be applied to each matched location independently, in that order, using the rule's existing type (`substitute`, `regex_replace`, or `map`). No new rule types SHALL be introduced.

#### Scenario: Wildcard over scalars
- **WHEN** a rule targets `tags[*]` with type `map` and mapping `{dev: prod}` on `tags: [dev, test]`
- **THEN** `tags` becomes `[prod, test]` (unmapped elements left unchanged per `map` semantics)

#### Scenario: Wildcard over object field
- **WHEN** a rule targets `containers[*].image` with type `regex_replace`
- **THEN** the regex replacement is applied to the `image` value of every element that has one

#### Scenario: Nested wildcards
- **WHEN** a rule targets `a[*].b[*].c` on nested arrays of objects
- **THEN** the transform is applied to every `c` reachable through that path, in document order, depth-first

#### Scenario: Wildcard on empty array is a no-op
- **WHEN** a rule targets `tags[*]` and `tags` is an empty list
- **THEN** the rule matches zero locations and the document is unchanged

#### Scenario: Wildcard on a non-array fails
- **WHEN** a rule targets `containers[*]` and `containers` is a scalar or mapping
- **THEN** the tool exits non-zero with a type-mismatch error, even if `if_exists` is `true`

### Requirement: Strict-by-default with per-rule `if_exists`

Rules SHALL treat a missing key anywhere along the target path as a hard error by default. A rule MAY set the optional boolean field `if_exists: true`, which redefines missing-key encounters as skips: the affected branch is left unchanged and the run continues. `if_exists` SHALL NOT suppress type-mismatch errors. The `if_exists` field SHALL default to `false`.

#### Scenario: Missing key fails by default
- **WHEN** a rule without `if_exists` targets `containers[*].image` and one element lacks the `image` key
- **THEN** the tool exits non-zero with an error naming the rule and the concrete path of the failing element (e.g. `containers[2]`)

#### Scenario: `if_exists` skips missing branches
- **WHEN** a rule with `if_exists: true` targets `containers[*].image` and some elements lack `image`
- **THEN** those elements are left untouched and elements with `image` are transformed

#### Scenario: `if_exists` at multiple depths
- **WHEN** a rule with `if_exists: true` targets `a[*].b[*].c` and one top-level element lacks `b` while another has `b` without `c`
- **THEN** both branches are skipped and all reachable `c` leaves are transformed

#### Scenario: `if_exists` never suppresses type errors
- **WHEN** a rule with `if_exists: true` walks a branch where a key-walk encounters a list, or a wildcard walk encounters a non-list
- **THEN** the tool exits non-zero with a type-mismatch error

### Requirement: Concrete-path error reporting

Path resolution errors SHALL report the concrete matched path with actual indices substituted for wildcards (e.g. `a[3].b[1]`), and SHALL include the rule name and the missing or mismatched segment, so operators can identify the exact failing element.

#### Scenario: Error identifies the failing element
- **WHEN** a strict rule targeting `containers[*].image` fails on the third element
- **THEN** the error message contains `containers[2]` (or the equivalent concrete path), the rule name, and the missing key

### Requirement: Path grammar validation

Target paths SHALL be validated before application. A path segment containing `[` in key position SHALL be rejected. The form `key.[n]` (bracket after a dot) SHALL be rejected. Malformed brackets (unclosed, non-integer content other than `*` or a valid integer) SHALL be rejected with a clear validation error naming the rule and the offending path.

#### Scenario: Bracket in key position rejected
- **WHEN** a rule target contains a literal key with `[` such as `weird[key].field`
- **THEN** validation fails with a non-zero exit and an error naming the rule and path

#### Scenario: Bracket after dot rejected
- **WHEN** a rule target uses `containers.[0].image`
- **THEN** validation fails with a non-zero exit and an error naming the rule and path

### Requirement: Backward compatibility of mapping-only paths

Existing rule files whose targets contain only dot-separated mapping keys SHALL behave exactly as before the change, with identical results and error behavior.

#### Scenario: Legacy rule file unchanged
- **WHEN** a rules file using only mapping-dot-notation targets is applied to a document
- **THEN** the output and any error behavior are identical to the previous version of the tool
