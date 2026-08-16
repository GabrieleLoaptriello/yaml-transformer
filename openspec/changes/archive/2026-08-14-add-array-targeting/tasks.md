# Tasks: add-array-targeting

## 1. Path tokenizer

- [x] 1.1 Implement tokenizer in `yaml_transformer/paths.py` producing `Key` / `Index` / `Wildcard` segments from `key`, `key[n]` (negative n allowed), and `key[*]` forms, composable at any position
- [x] 1.2 Reject invalid paths with clear errors naming the rule and path: `[` in key position, `key.[n]`, unclosed brackets, non-integer/non-`*` bracket content
- [x] 1.3 Unit tests for tokenizer covering all grammar edge cases (see design.md Risks)

## 2. Multi-match resolution and write-back

- [x] 2.1 Rewrite `resolve_path` to return an ordered list of `(location, value)` pairs: singleton for wildcard-free paths, cartesian document-order depth-first fan-out for wildcards; empty list for `[*]` on an empty array
- [x] 2.2 Make `set_path` location-aware (write through the segment list)
- [x] 2.3 Raise type-mismatch errors when `Index`/`Wildcard` meets a non-list or `Key` meets a non-dict, with rule name and concrete path; raise strict missing-key errors with concrete substituted indices and available keys listed
- [x] 2.4 Unit tests: index resolution (incl. negative, out-of-range), wildcard fan-out (single, nested, empty array), type mismatches, concrete-path error messages

## 3. Rule engine fan-out

- [x] 3.1 Loop rule application over all resolved locations in `rules.py`; single-target behavior preserved as the zero-wildcard case
- [x] 3.2 Support optional per-rule `if_exists` (default `false`): missing-key encounters become skips; type mismatches and `regex_replace`-on-non-string still raise per element
- [x] 3.3 Validate `if_exists` as a boolean at rule validation time
- [x] 3.4 Unit tests: `substitute`/`regex_replace`/`map` over scalar arrays and object-array fields; `if_exists` skip behavior at multiple depths; element-level type errors

## 4. Compatibility and integration

- [x] 4.1 Integration test: legacy mapping-only rules files produce output identical to pre-change behavior (incl. error paths)
- [x] 4.2 CLI end-to-end tests: index targeting, wildcard (single + nested) targeting, `if_exists`, failure exits with concrete-path messages
- [x] 4.3 Update README: path grammar section, `if_exists` in rule format table, strictness behavior notes
