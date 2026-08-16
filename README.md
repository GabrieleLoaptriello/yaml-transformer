# Data Product Migration Tool — YAML Transformer

A command-line tool that applies a declarative rules file to transform an input
YAML file in a repeatable, auditable way. Designed for data product migrations
where transformations should live in version control as data, not ad-hoc scripts.

## Installation

Requires Python 3.10+.

Install the CLI from a checkout of this repository:

```bash
pip install .
```

or, for an isolated installation that won't touch your environment:

```bash
pipx install .
```

This installs the package and its single dependency,
[PyYAML](https://pyyaml.org/), and puts a `yaml-transformer` command on your
`PATH`.

If you prefer to run from a checkout without installing, you can instead
install just the dependency and use the module invocation:

```bash
pip install -r requirements.txt
```

## Usage

After installation, run the CLI as a plain command:

```bash
yaml-transformer <input.yaml> <rules.yaml> [--output <output.yaml>]
```

Equivalent module invocation (also works from a checkout with the
dependency installed):

```bash
python -m yaml_transformer <input.yaml> <rules.yaml> [--output <output.yaml>]
```

- `<input.yaml>` — path to the YAML file to transform (required)
- `<rules.yaml>` — path to the rules file (required)
- `--output <output.yaml>` — write the result to a file instead of stdout

### Example

Given `input.yaml`:

```yaml
name: my-service
description: old-service frontend
status: active
tier: free
metadata:
  labels:
    env: dev
```

and `rules.yaml`:

```yaml
- name: swap-env
  target: metadata.labels.env
  type: substitute
  value: prod

- name: rename-service
  target: description
  type: regex_replace
  pattern: old-service
  replacement: new-service

- name: upgrade-tier
  target: tier
  type: map
  mapping:
    free: basic
    premium: enterprise
```

running:

```bash
python -m yaml_transformer input.yaml rules.yaml
```

prints the transformed document to stdout:

```yaml
name: my-service
description: new-service frontend
status: active
tier: basic
metadata:
  labels:
    env: prod
```

## Target Path Grammar

A rule `target` is a path over nested mappings and arrays:

| Form      | Meaning                                                        |
| --------- | -------------------------------------------------------------- |
| `key`     | Walk the `key` of a mapping                                     |
| `key[n]`  | Index element `n` of the array at `key` (negative allowed)      |
| `key[*]`  | Every element of the array at `key` (wildcard)                  |

Segments compose freely at any position and depth, so all of these are
valid targets:

- `metadata.labels.env` — plain nested keys
- `spec.containers[0].image` — pin a rule to the first container's image
- `spec.containers[-1].image` — the last element (`[-1]` has Python semantics)
- `containers[*].image` — the `image` of every container
- `pods[*].containers[*].image` — nested wildcards fan out to every match,
  applied in document order, depth-first

With a wildcard, the rule's transform is applied independently to every
matched element. A wildcard over an empty array matches nothing and is a
no-op. No new rule types were added: `substitute`, `regex_replace`, and `map`
all fan out over wildcard matches unchanged.

**Grammar restrictions** (rejected at validation, before any rule runs):
brackets are reserved for indexing, so a key may not contain `[`; the form
`key.[0]` (bracket after a dot) is rejected; bracket content must be an
integer or `*`; brackets must be closed.

### Modifying List Elements

Given `input.yaml`:

```yaml
apiVersion: v1
kind: Deployment
spec:
  replicas: 2
  containers:
    - name: frontend
      image: registry.example.com/frontend:1.2.3
      ports:
        - 80
        - 443
    - name: backend
      image: registry.example.com/backend:0.9.0
      ports:
        - 8080
```

you can target list elements by index (`[0]`, negative `[-1]`) or fan out
over every element with `[*]`:

```yaml
# Pin a rule to the first container
- name: bump-first-image
  target: spec.containers[0].image
  type: substitute
  value: registry.example.com/frontend:1.3.0

# Negative index: the last container (Python semantics)
- name: retag-last-image
  target: spec.containers[-1].image
  type: regex_replace
  pattern: ':0\.9\.0$'
  replacement: ':1.0.0'

# Nested wildcards: every port of every container
- name: update-every-port
  target: spec.containers[*].ports[*]
  type: map
  mapping:
    80: 8080
    443: 8443
```

running `python -m yaml_transformer input.yaml rules.yaml` prints:

```yaml
apiVersion: v1
kind: Deployment
spec:
  replicas: 2
  containers:
  - name: frontend
    image: registry.example.com/frontend:1.3.0
    ports:
    - 8080
    - 8443
  - name: backend
    image: registry.example.com/backend:1.0.0
    ports:
    - 8080
```

With wildcards, `if_exists` is evaluated per matched element — elements that
lack the key are skipped instead of failing the run:

```yaml
- name: downgrade-prod-only
  target: spec.containers[*].env
  type: substitute
  value: staging
  if_exists: true
```

Here every container without an `env` key is simply left alone.

## Rule File Format

The rules file is a YAML list. Each rule **must** define:

| Field    | Description                                              |
| -------- | -------------------------------------------------------- |
| `name`   | Human-readable rule name, used in error messages          |
| `target` | Target path (see the grammar above)                       |
| `type`   | One of the supported rule types below                     |

and **may** define:

| Field       | Description                                                                                                          |
| ----------- | -------------------------------------------------------------------------------------------------------------------- |
| `if_exists` | Optional boolean (default `false`). When `true`, branches where a key is missing are skipped instead of failing.      |

Plus the parameters required by the chosen type. Supported rule types:

### `substitute`

Replaces the value at the target path with a literal value.

| Parameter | Description            |
| --------- | ---------------------- |
| `value`   | The replacement value. |

### `regex_replace`

Replaces every substring matching a regex pattern within the **string** value
at the target path. Applying it to a non-string value is an error. If the
pattern does not match, the value is left unchanged.

| Parameter     | Description                          |
| ------------- | ------------------------------------ |
| `pattern`     | Python `re` regular expression.      |
| `replacement` | Replacement string (supports groups). |

### `map`

Replaces the value at the target path by looking it up in a key-value table.
Values not present in the table are left unchanged.

| Parameter | Description                |
| --------- | -------------------------- |
| `mapping` | Key-value lookup table.    |

## Behavior Notes

- **Rule order matters.** Rules are applied sequentially in file order; later
  rules operate on the results of earlier rules. Each rule's wildcard match
  set is computed once, up front — a rule only ever rewrites existing values,
  so locations stay valid even under fan-out.
- **Strict by default, opt-in leniency.** A missing key anywhere along the
  target path is a hard error. A rule may set `if_exists: true` to skip
  missing branches instead. `if_exists` never suppresses type mismatches:
  wrong shape is always a migration-blocking bug. Concretely:
  - `key[n]` or `key[*]` on a non-array → error (even with `if_exists`);
  - a key walk into a non-mapping → error (even with `if_exists`);
  - `regex_replace` on a non-string element → error (even with `if_exists`),
    raised per element.
- **Concrete-path error reporting.** Path failures name the rule, the failing
  segment, and the concrete matched path with actual indices substituted for
  wildcards (e.g. `containers[2]`), plus the available keys, so you can find
  the exact failing element. Note that a wildcard match set grows with the
  document size (cartesian across nested wildcards); this is fine for
  migration-sized documents but worth knowing for very large ones.
- **Fail-fast validation.** The tool exits non-zero with a clear error when the
  input or rules file is missing, a rule is missing required fields, uses an
  unsupported type, has a non-boolean `if_exists`, has a malformed target
  path, or targets a path that does not exist.
- **Comments are not preserved.** The tool parses and re-emits YAML, so
  comments and exact original formatting may be dropped. Treat the output as
  the new source of truth.

## Development

Run the test suite with:

```bash
python -m pytest tests/
```

## Project Layout

```
yaml_transformer/   # CLI package (loader, path resolution, rule engine)
tests/              # Unit and integration tests
```
