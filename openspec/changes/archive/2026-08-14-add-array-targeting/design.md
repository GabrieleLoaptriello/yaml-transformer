# Design: add-array-targeting

## Context

See `proposal.md` — Why. Today `paths.py` resolves targets via `dotted_path.split(".")` walking dicts only; `rules.py` resolves a single value, transforms it, and writes it back. Arrays are unrepresentable in target paths. The whole path engine is ~40 lines; this change rewrites it but leaves the three rule transforms untouched.

## Goals / Non-Goals

**Goals:**
- One path grammar that uniformly covers key walks, integer indexing, and wildcard fan-out, composable at any position and nesting depth.
- Preserve the fail-fast contract: strict by default, type mismatches never forgivable.
- Keep error messages operator-grade (concrete indices, rule name, offending segment).
- Zero new rule types; existing transforms fan out unchanged.

**Non-Goals:**
- Conditionals / `when` guards (frozen as nice-to-have).
- `each` rule with nested sub-rules (N sibling rules with wildcards cover the near-term cases).
- Slices (`[0:2]`) — breaks "one target, one value" semantics.
- Field addition/deletion, comment preservation.

## Decisions

### D1: Tokenizer instead of `split(".")`

`paths.py` gains a tokenizer producing a segment list of `Key(name)`, `Index(n)`, `Wildcard`. Bracket syntax binds to the immediately preceding key (`key[n]`), matching the user's proposed syntax. Keys containing `[` are rejected as reserved; `key.[n]` is rejected.

*Alternatives considered:* adopting full JSONPath (rejected — far larger grammar, semantics mismatch for our strict/fail-fast model, new dependency surface); regex-only parsing of the final segment (rejected — indexes must compose mid-path).

### D2: Resolution returns a list of concrete locations

`resolve_path` returns an ordered list of `(location, value)` pairs — a singleton for paths without wildcards, the cartesian fan-out (document order, depth-first) for paths with wildcards. `set_path` becomes location-aware, writing through the same segment list.

*Why:* fan-out then reduces to a trivial loop in `rules.py`; single-target behavior is the zero-wildcard special case, guaranteeing backward compatibility structurally rather than by parallel code paths.

### D3: Per-rule, in-place, per-rule-batch application

The match set is computed once per rule; transforms mutate the document in place, in match order. Rules remain sequential, so later rules see earlier rules' writes. A rule that adds array elements is picked up by the *next* rule's wildcard (not by its own, already-computed match set) — consistent and predictable.

### D4: `if_exists` as a rule field, not a CLI flag

Leniency lives in the versioned rules file next to the intent it modifies. A CLI flag would hide migration semantics in the invocation, unversioned. `if_exists` redefines only missing-key encounters as skips; type mismatches (non-list under `Index`/`Wildcard`, non-dict under `Key`, non-string under `regex_replace`) always raise.

### D5: Strict is the default, absence ≠ wrong type

Principle: *absence is forgivable when opted in; wrong shape never is.* A missing key says "this element didn't have it"; a type mismatch says "the data isn't shaped like the rules promised" — the latter is the migration-blocking bug class.

### D6: No `each` rule type

Multi-field rewrites of object elements are expressed as N sibling wildcard rules (`containers[*].image`, `containers[*].name`). Verbose but predictable. Revisit if real migrations show the verbosity hurts.

## Risks / Trade-offs

- [Tokenizer correctness is the new critical path] → exhaustive unit tests for grammar edge cases (`[` in keys, `key.[n]`, unclosed brackets, `[*]` mixed with indices, negative indices, whitespace inside brackets).
- [Error-message quality becomes the UX under wildcards] → treat concrete-path error strings as a spec requirement (see specs), test message content, include available keys in missing-key errors.
- [Match-set blowup with deeply nested wildcards] → acceptable for migration-sized documents; note in README; no v1 mitigation.
- [In-place mutation during iteration] → match locations are resolved before mutating; locations remain valid because transforms change values, not structure (no rule type adds/removes keys).
- [Backward-compat regression] → legacy rule files must produce byte-identical output; covered by an explicit compat test requirement.

## Migration Plan

Purely additive. Deploy is a normal release; existing rules files need no changes. Rollback = previous release; no data or config format to migrate.

## Open Questions

- None blocking. (Whether skipped branches under `if_exists` should be surfaced in a future audit/dry-run output is deferred to the separate audit-trail discussion.)
